"""Paired legal-support and free-generation diagnostics for the frozen model family."""
from collections import Counter, defaultdict
import hashlib
from pathlib import Path
from time import monotonic
from types import FunctionType, MethodType
import sys

import numpy as np
import torch
from scipy.special import softmax, rel_entr

from model141 import grammar_objects, native_dual, sequence, event_ids, BOS, EOS, rng_vocab
from condition141 import DualScheduler, inputs, setup
from generate115 import B2Unmasked
from b2_prompt import ScopedScheduler
from inference.scheduler_interface import Scheduler
from request_state_manager import stream
from p146 import *
from train146 import D_ARMS
import train141

AXES=("center","E_low","E_high","G_low","G_high")


def intervention(t,axis):
    e=float(t["target"]);g=float(t["reference_gap"])
    return (e+{"E_low":-.35,"E_high":.35}.get(axis,0.),
            max(0.,g+{"G_low":-.50,"G_high":.50}.get(axis,0.)))


def checkpoints(arm):
    d=DATA/"training"/arm
    q=list(csv_rows(d/"validation.csv"))
    by={int(r["step"]):r for r in q if r["condition"]=="correct" and r["fold"]!="calibration"}
    available={i: INIT|{"path":r["checkpoint"],"sha256":r["checkpoint_sha256"],"step":i}
               for i,r in by.items() if i}
    return by,available


def c_candidates():
    scores,weights=checkpoints("C_MLE")
    top=None;accepted=100.
    for step,r in sorted(scores.items()):
        if not step:continue
        delta=float(r["token_nll"])
        if accepted-delta>=.002:
            accepted=delta;top=step
    assert top is not None
    cp=[128,512,2048,top]
    return {f"C_{x}":weights[x] for x in dict.fromkeys(cp) if x in weights},top


def r_ck(arm, step=None):
    a,b=checkpoints(arm)
    return b[step if step is not None else max(b)]


@torch.inference_mode()
def probe(checks, guard):
    rr=ordered([r for r in authentic() if r["split"]=="Calibration"],"P146 E fixed teacher forcing")[:64]
    folder=SEC["E"]
    keys=[]; states=[]
    for r in rr:
        a=sequence(r["seq"])
        ro,_,_,su,_=event_ids(a)
        keys.append(dict(id=r["id"],comp=r["composition"],system=r["system"],seq_sha=r["seq_sha"],cif_sha=r["cif_sha"],source=r["material"],n=len(a)))
        states.append((a,ro,su))
    table(folder/"prefix_const_manifest.csv",keys)
    dif=[]
    from p141core import SYSTEMS
    for tag,ck in checks.items():
        guard.check()
        m=native_dual(ck,"cuda").eval()
        arrays={}
        for r,(tokens,roles,allowed) in zip(rr,states,strict=True):
            base={"target":r["prop"][0],"reference_gap":r["prop"][1]}
            cond=torch.tensor([intervention(base,x) for x in AXES],dtype=torch.float32,device="cuda")
            x=torch.tensor([[BOS,*tokens[:-1]]]*5,device="cuda")
            y=torch.eye(7,device="cuda")[[SYSTEMS.index(r["system"])]*5]
            z=m(x,prop=cond,sym=y)[0].cpu().numpy()
            mask=np.zeros(z.shape[1:],dtype=bool)
            for j,use in enumerate(allowed):mask[j,list(use)]=True
            arrays[r["id"]+"_logits"]=z;arrays[r["id"]+"_legal"]=mask
            arrays[r["id"]+"_roles"]=np.asarray(roles);arrays[r["id"]+"_next"]=np.asarray(tokens)
            P=softmax(z.astype(np.float64),axis=-1)
            PC=softmax(np.where(mask,z.astype(np.float64),-np.inf),axis=-1)
            PI=softmax(np.where(~mask,z.astype(np.float64),-np.inf),axis=-1)
            mass=(P*mask).sum(-1)
            def JS(a,b):
                u=(a+b)/2
                return (rel_entr(a,u).sum(-1)+rel_entr(b,u).sum(-1))/2
            for axis,u,v,j in (("eform",1,2,0),("gap",3,4,1)):
                tv=.5*np.abs(P[u]-P[v]);sign=np.argsort(-PC[[u,v]],axis=-1)
                raw=JS(P[u],P[v]);leg=JS(PC[u],PC[v]);ill=JS(PI[u],PI[v])
                for jj,token in enumerate(tokens):
                    legal_n=int(mask[jj].sum())
                    loc=jj/(len(tokens)-1) if len(tokens)>1 else 0.
                    valid=mask[jj]
                    se,sf=z[u,jj,valid].astype(np.float64),z[v,jj,valid].astype(np.float64)
                    if legal_n>=2:
                        from scipy.stats import rankdata
                        r1=rankdata(se); r2=rankdata(sf)
                        rho=float(np.corrcoef(r1,r2)[0,1]) if np.std(r1)>0 and np.std(r2)>0 else None
                    else:rho=None
                    dif.append(dict(model=tag,checkpoint_sha=ck["sha256"],id=r["id"],composition=r["composition"],position=jj,
                      position_fraction=loc,phase="eos" if token==EOS else roles[jj],axis=axis,legal_n=legal_n,
                      low=float(cond[u,j]),high=float(cond[v,j]),JS_full=raw[jj],JS_legal=leg[jj],JS_illegal_conditioned=ill[jj],
                      legal_mass_low=mass[u,jj],legal_mass_high=mass[v,jj],
                      legal_mass_change=mass[v,jj]-mass[u,jj],illegal_mass_low=1-mass[u,jj],illegal_mass_high=1-mass[v,jj],
                      top1_full_changed=int(P[u,jj].argmax()!=P[v,jj].argmax()),top1_legal_changed=int(sign[0,jj,0]!=sign[1,jj,0]),
                      legal_rank_spearman=rho,valid_TV_unconditioned=tv[jj,valid].sum(),invalid_TV_unconditioned=tv[jj,~valid].sum(),
                      reference_logp_full_delta=float(np.log(P[v,jj,token]/P[u,jj,token])),reference_logp_legal_delta=float(np.log(PC[v,jj,token]/PC[u,jj,token]))))
        np.savez_compressed(folder/f"{tag}_complete_logits_and_masks.npz",**arrays)
        print("fixed-prefix",tag,len(rr),flush=True)
        del m
    table(folder/"P146E_Conditional_Logit_Response.csv",dif)
    groups=defaultdict(list)
    for r in dif:
        groups[r["model"],r["axis"],r["phase"],"forced_singleton" if r["legal_n"]==1 else "genuine_choice"].append(r)
    agg=[]
    for k,g in sorted(groups.items()):
        row=dict(zip(("model","axis","phase","support_state"),k))
        row.update(n=len(g),structures=len({r["id"] for r in g}))
        for x in ("JS_full","JS_legal","JS_illegal_conditioned","legal_mass_low","legal_mass_high","legal_mass_change",
                  "top1_full_changed","top1_legal_changed","legal_rank_spearman","valid_TV_unconditioned","invalid_TV_unconditioned"):
            rr=[h[x] for h in g if h[x] is not None]
            row[x]=float(np.mean(rr)) if rr else None
        agg.append(row)
    table(folder/"P146E_Event_Level_Response.csv",agg)
    table(folder/"P146E_Legal_Support_JS_Analysis.csv",[r for r in agg if r["support_state"]=="genuine_choice"])
    return len(dif)


def request(t,key,policy,axis,num,trial):
    req=f"P146|{key}|{t['target_id']}|{num}"
    if axis in AXES:
        e,g=intervention(t,axis)
    else:
        e,g=map(float,t[axis])
    x=dict(request_id=req,candidate_id=trial,draw_index=num,target_id=t["target_id"],target_system=t["system"],
           condition={"formation_energy_per_atom":e},model_gap_input=g,reference_gap=g,
           sampling_seed=int(identity("P146|seed|"+key)[:15],16),rng=int(identity(req+"|sample")[:15],16),
           reconstruction_seed=int(identity(req+"|P96")[:8],16),training_seed=14142,composition=t["composition"],atom_symbols=t["atom_symbols"],
           prompt=t["prompt"],prompt_sha256=t["prompt_sha256"],stage=key,method=policy,axis=axis)
    x["tape_sha256"]=hashlib.sha256(stream(x).astype("<f8").tobytes()).hexdigest()
    if "reference" in t:x["memorized_reference"]=t["reference"]
    return x


def decode(guard,m,g,config,ck,panel,axes,decodes,draws,tag,stage):
    d=DATA/stage
    d.mkdir(exist_ok=True)
    for a in axes:
        for mode in decodes:
            policy=tag+"__"+mode+"__"+a
            path=d/(policy+"_outputs.json")
            if path.exists():continue
            out=[]
            before=monotonic()
            counts=Counter()
            cls=ScopedScheduler if tag=="CURRENT" else (DualScheduler if mode=="C2" else B2Unmasked)
            reqs=[request(t,stage,policy,a,k,i*draws+k) for i,t in enumerate(panel) for k in range(draws)]
            for j in range(0,len(reqs),20):
                guard.check()
                rows=reqs[j:j+20]
                s=cls(m,g,config,"cuda",trace=False)
                if mode=="C0":
                    method=Scheduler._step
                    s._step=MethodType(FunctionType(method.__code__,dict(method.__globals__,tensor_inputs=inputs),method.__name__),s)
                for r in rows:s.submit_request(r)
                torch.cuda.synchronize()
                while s.waiting or s.active:
                    if s.iteration%32==0:guard.check()
                    s.schedule_iteration()
                torch.cuda.synchronize()
                measure=s.collect_metrics()
                counts["suffix_forward_batches"]+=len(measure["iterations"])
                counts["suffix_active_rows"]+=sum(row["physical_rows"] for row in measure["iterations"])
                counts["prefill_rows"]+=s.cache.prompt_row_tokens
                counts["prefill_batches"]+=1+max(len(r["prompt"]) for r in rows)
                for r in measure["records"]:
                    assert r["tape_sha256"]==hashlib.sha256(stream(r).astype("<f8").tobytes()).hexdigest()
                    r.update(record_id=policy+":"+r["request_id"],policy=policy,checkpoint_sha256=ck["sha256"])
                    if r["terminal"]!="EOS_FINISHED" or r["readout_status"]!="OK":r["slices"]=""
                    out.append(r)
            assert len(out)==len(reqs), (policy,len(out),len(reqs))
            save(path,out)
            save(d/(policy+"_receipt.json"),dict(arm=policy,weight=ck["sha256"],training_update_seed=14142 if "step" in ck else None,
                 native_initial_seed=ck.get("seed"),counts=counts,requests=len(out),wall_s=monotonic()-before,
                 terminals=Counter(r["terminal"] for r in out)))
            print(stage,policy,len(out),round(monotonic()-before,2),flush=True)


def memorization(n):
    from semantic_prefix_aligner import scan
    g,_,_=grammar_objects()
    rows=read(MAN/f"memorization_{n}.json")
    prep=[]
    for r in rows:
        tokens=sequence(r["seq"])
        e=next(item for item in scan(g,tokens) if item.role=="second")
        # First edge starts with an already emitted endpoint. Keep composition
        # and native prefix, and sample all remaining tokens.
        prefix=list(tokens[:e.position-1])+[rng_vocab["0"]]
        prep.append(dict(target_id=r["id"],target=r["prop"][0],reference_gap=r["prop"][1],composition=r["composition"],
          system=r["system"],atom_symbols=list(e.atoms),prompt=prefix,prompt_sha256=identity(repr(prefix)),reference=r["seq"],
          shuffle=r["shuffled"],wrong=r["wrong"]))
    return prep


def main(lease):
    train141.ROOT=ROOT
    guard=train141.GpuGuard(lease,allow_own=False)
    assert not guard.lk["idle_resident_pids"]
    torch.set_num_threads(1)
    assert str(torch.cuda.get_device_properties(0).uuid) in (guard.uuid,guard.uuid.removeprefix("GPU-"))
    f=read(MAN/"discovery64.json")
    v=read(HIST_MAN/"validation_targets.json")
    c,top=c_candidates()
    cmain=c[f"C_{top}"]
    step=512
    d={x:r_ck(x,step) for x in D_ARMS if x!="T01_MLE_single"}
    ds=r_ck("T01_MLE_single",384)
    low={"T01_Continuous_LOW":r_ck("T01_Continuous",128),"T01_NCE_LOW":r_ck("T01_NCE",128),
         "T01_Fixed_LOW":r_ck("T01_Fixed",128),"T01_MLE_LOW":r_ck("T01_MLE",128)}
    save(MAN/"inference_identity.json",dict(current="P116 seed9301 conditional e-form, reference gap only",f_panel=sha(MAN/"discovery64.json"),
         init=INIT,candidate_mle=c,nll_selected_pending_validation=f"C_{top}",equal_exposure_step=step,
         rank=d,rank_low=low,rank_single_matched_to_low=ds))
    for tag,ck in {"T0":INIT,**c,**low,"T01_MLE_single_low":ds}.items():
        guard.check()
        m,g,cfg,_=setup("cuda","DUAL_CENTER",ck)
        decode(guard,m,g,cfg,ck,v,("center",),("C2",),8,tag,"validation")
        del m
    # The CPU evaluation of this panel can run while the other probes finish.
    save(MAN/"validation_inference_done.json",dict(complete=True,targets=len(v),proposed_mle_step=top))
    probe({"T0":INIT,"C_MLE":cmain,"T01":d["T01_Continuous"]},guard)
    for n in (32,128):
        guard.check()
        ck=r_ck("B"+str(n))
        m,g,cfg,_=setup("cuda","DUAL_CENTER",ck)
        decode(guard,m,g,cfg,ck,memorization(n),("center","shuffle","wrong"),("C0","C2"),3 if n==32 else 1,"B"+str(n),"memory")
        del m
    for tag,ck in {"T0":INIT,f"C_{top}":cmain,"T01_Continuous":d["T01_Continuous"]}.items():
        guard.check()
        m,g,cfg,_=setup("cuda","DUAL_CENTER",ck)
        decode(guard,m,g,cfg,ck,v,AXES,("C0","C2"),8,tag,"response")
        del m
    save(MAN/"response_inference_done.json",dict(complete=True,targets=len(v),proposed_mle_step=top))


def discovery(lease):
    train141.ROOT=ROOT
    guard=train141.GpuGuard(lease,allow_own=False)
    assert not guard.lk["idle_resident_pids"]
    torch.set_num_threads(1)
    assert str(torch.cuda.get_device_properties(0).uuid) in (guard.uuid,guard.uuid.removeprefix("GPU-"))
    ident=read(MAN/"inference_identity.json")
    assert sha(MAN/"discovery64.json")==ident["f_panel"]
    gate=read(MAN/"selection_before_discovery.json")
    ck=ident["candidate_mle"][gate["selected"]]
    f=read(MAN/"discovery64.json")
    for tag,weight in {"CURRENT":INIT,"T0":INIT,"C_MLE":ck,**ident["rank"]}.items():
        guard.check()
        m,g,cfg,h=setup("cuda","CURRENT_C2" if tag=="CURRENT" else "DUAL_CENTER",weight)
        decode(guard,m,g,cfg,weight|{"sha256":h},f,("center",),("C2",),8,tag,"discovery")
        del m
    save(MAN/"discovery_inference_done.json",dict(complete=True,targets=len(f),seed=14142,mle=ck["sha256"]))

if __name__=="__main__":
    if len(sys.argv)==2:main(sys.argv[1])
    else:discovery(sys.argv[1])
