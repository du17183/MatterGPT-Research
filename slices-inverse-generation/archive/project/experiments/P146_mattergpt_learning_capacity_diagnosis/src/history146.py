"""Audit optimizer membership, real update logs and model deltas in P145."""
from collections import defaultdict
from pathlib import Path
import json
import numpy as np
import torch

from p146 import *
from model141 import EventModel
from train146 import categories

def delta_params(arm,state,init,tag):
    groups=defaultdict(lambda:dict(parameters=0,changed_parameters=0,sum_ref2=0.,sum_diff2=0.,max_abs_delta=0.))
    for k in init:
        if k.endswith('.mask'):
            assert torch.equal(init[k],state[k]), f'Changed causal buffer {k}'
            continue
        a=init[k].detach().float().flatten()
        b=state[k].detach().float().flatten()
        diff=b-a
        group=categories(k) if tag=="native" else "aux"
        roles=([group,"transformer"]+(["backbone_blocks"] if k.startswith(("blocks_1.","blocks_2.")) else [])) if tag=="native" else [group]
        for role in roles:
            m=groups[role]
            m["parameters"]+=a.numel()
            m["changed_parameters"]+=int((diff!=0).sum())
            m["sum_ref2"]+=float(torch.dot(a,a))
            m["sum_diff2"]+=float(torch.dot(diff,diff))
            m["max_abs_delta"]=max(m["max_abs_delta"],float(diff.abs().max()))
    return [dict(arm=arm,module=g,relative_L2=(m["sum_diff2"]/m["sum_ref2"])**.5 if m["sum_ref2"] else None,**m) for g,m in groups.items()]

def main():
    import torch
    import matplotlib.pyplot as plt
    from model141 import native_dual
    torch.set_num_threads(1)
    own=SEC["A"]
    assert sha(INIT["path"])==INIT["sha256"]
    baseline=torch.load(INIT["path"],map_location="cpu",weights_only=True)
    if "model" in baseline:baseline=baseline["model"]
    config=read(HIST_MAN/"pilot_training_design.json")
    summary=[];delta=[];curve=[]
    for arm_dir in sorted(HIST.glob("P14*/training/T*")):
        arm=arm_dir.name
        rec=read(arm_dir/"training_receipt.json")
        applied=[json.loads(s) for s in (arm_dir/"updates.jsonl").open()]
        validation=list(csv_rows(arm_dir/"checkpoints.csv"))
        tape_n=np.load(arm_dir/"sample_tape.npy",allow_pickle=False)
        assert [a["step"] for a in applied]==list(range(1,len(tape_n)+1))
        assert rec["initial_sha"]==INIT["sha256"] and len(applied)==rec["updates"]
        last=applied[-1]
        assert last["tokens_total"]==rec["total_tokens"]==sum(a["tokens"] for a in applied)
        chosen=rec["validation_selected"]["checkpoint_sha256"]
        eval_id=read(HIST_DATA/"gpu_discovery"/f"{arm}_receipt.json")["weight"]
        assert eval_id==chosen
        last_cp=validation[-1]
        assert int(last_cp["step"])==len(applied) and sha(last_cp["checkpoint"])==last_cp["checkpoint_sha256"]
        p=torch.load(last_cp["checkpoint"],map_location="cpu",weights_only=True)
        assert p["init_sha256"]==INIT["sha256"] and p["seed"]==14142 and p["step"]==len(applied)
        assert set(p["model"])==set(baseline)
        dv=delta_params(arm,p["model"],baseline,"native")
        if p["aux"]:
            torch.manual_seed(config["training_seed"])
            m=native_dual(INIT)
            q=EventModel(m,arm)
            st={k:v for k,v in q.state_dict().items() if not k.startswith("base.")}
            assert set(st)==set(p["aux"])
            dv+=delta_params(arm,p["aux"],st,"aux")
            del m,q,st
        delta+=dv
        stats={d["module"]:d for d in dv}
        assert stats["transformer"]["parameters"]==INIT["parameters"]==rec["backbone_parameters"]
        assert stats["transformer"]["parameters"]+stats.get("aux",{}).get("parameters",0)==rec["trainable_parameters"]
        summary.append(dict(arm=arm,init_sha256=INIT["sha256"],last_sha=last_cp["checkpoint_sha256"],evaluation_sha=chosen,
            evaluated_trained_checkpoint=True,total_params=rec["trainable_parameters"],trainable_params=rec["trainable_parameters"],native_params=rec["backbone_parameters"],
            trunk_changed=stats["backbone_blocks"]["changed_parameters"]>0,embedding_changed=stats["embedding"]["changed_parameters"]>0,
            condition_changed=stats["condition"]["changed_parameters"]>0,aux_changed=stats.get("aux",{}).get("changed_parameters",0)>0,
            lora=False,lora_r=None,lora_location=None,steps=len(applied),batch=tape_n.shape[1],unique_row_indices=int(np.unique(tape_n).size),
            examples_or_pref_pairs=int(tape_n.size),exposure_epochs=tape_n.size/rec["train_items"],training_tokens=rec["total_tokens"],
            total_padded_model_positions=sum(a.get("nominal_positions",0) for a in applied) if "nominal_positions" in last else None,
            lr_last=last["lr"],warmup=config["warmup_updates"],accumulate=config["gradient_accumulation"],optimizer=config["optimizer"],
            weighted_objective_first_update=applied[0]["loss"],weighted_objective_last_update=last["loss"],pre_update_validation_nll=last_cp["validation_initial_nll"],
            last_validation_nll=last_cp["validation_nll"],selected_step=rec["validation_selected"]["step"],selected_validation_nll=rec["validation_selected"]["validation_nll"],
            selection="minimum correct condition NLL on 32 validation sequences among two post-update saves",
            gradient_min=min(a["gradient_norm"] for a in applied),gradient_max=max(a["gradient_norm"] for a in applied),
            nonfinite_rows=sum(not np.isfinite(a["gradient_norm"]) or not np.isfinite(a["loss"]) for a in applied),
            zero_global_grad_rows=sum(a["gradient_norm"]==0 for a in applied),gpu_seconds=rec["gpu_clock_s"],gpu_event_seconds=sum(a["gpu_event_s"] for a in applied),log=str(arm_dir/"updates.jsonl")))
        curve.extend([dict(arm=arm,step=0,tokens=0,val_nll=float(last_cp["validation_initial_nll"]))]+
                     [dict(arm=arm,step=int(r["step"]),tokens=int(r["tokens_total"]),val_nll=float(r["validation_nll"])) for r in validation])
        print(arm,len(applied),stats["transformer"]["relative_L2"],stats["condition"]["relative_L2"],flush=True)
    assert len(summary)==15
    table(own/"P146A_15_Training_Arms_Audit.csv",summary)
    table(own/"P146A_Parameter_Update_Analysis.csv",delta)
    table(own/"P146A_Validation_NLL_Snapshots.csv",curve)
    fig,axes=plt.subplots(1,3,figsize=(14,4.4),sharey=True)
    for m,ax in zip(("T01","T02","T03"),axes):
        for arm in [r["arm"] for r in summary if r["arm"].startswith(m)]:
            q=[r for r in curve if r["arm"]==arm]
            ax.plot([r["step"] for r in q],[r["val_nll"] for r in q],".-",label=arm.replace(m+"_",""))
        ax.set(xlabel="Recorded optimizer updates",title=m)
        ax.legend(fontsize=7)
    axes[0].set_ylabel("Validation token NLL (nat)")
    fig.tight_layout()
    fig.savefig(own/"P146A_Validation_NLL_Curves.png",dpi=185)

if __name__=="__main__":main()
