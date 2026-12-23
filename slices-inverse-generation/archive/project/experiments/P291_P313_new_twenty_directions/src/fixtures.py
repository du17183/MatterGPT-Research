"""Replay sealed requests into native C2 states and frozen hidden activity."""
from lab268 import dataset, frozen, CP, C2, TOKENS, WINDOW, Masks, new_state, ar, conditions, sha
from pathlib import Path
from collections import defaultdict
import csv,json,ast
import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[1]
@torch.inference_mode()
def main():
    torch.set_num_threads(2)
    model=ar.load(CP,"cpu")
    props,_=conditions()
    records=[]
    hist=[]
    old=ROOT.parent/"P268_P290_constrained_generation_second_contribution"
    sources=json.loads((old/"manifests/historical_asset_lock.json").read_text())
    prior=list(csv.DictReader((old/"P268_baseline_audit/P268_Request_Trace_Manifest.csv").open()))
    assert {r["checkpoint_sha"] for r in prior}=={sha(CP)}
    for key in sorted({r["raw_file"] for r in prior}):
        assert sha(Path(key))==sources[key]
    raw={r["row_id"]:r for key in sorted({r["raw_file"] for r in prior})
         for r in map(json.loads,Path(key).read_text().splitlines()) if r["arm"]=="B1"}
    assert len(raw)==len(prior)==288
    tensors={k:[] for k in ("hidden","untrained_readout","logits","probs","legal")}
    for cohort in ("dev","val","disc"):
        rows=[]
        for r in (r for r in prior if r["source"]==cohort):
            actual=raw[r["row_id"]]
            r.update(condition=ast.literal_eval(r["condition"]),draw=int(r["draw"]),tokens=actual["tokens"],
                     seed=actual["sampling_seed"],qualified=r["qualified"]=="True",joint=r["joint"]=="True")
            rows.append(r)
        assert len(rows)==96
        jsonrows=[]
        groups=defaultdict(list)
        for r in rows:
            groups[r["target"]].append(r)
            jsonrows.append({k:v for k,v in r.items() if k!="text"})
        with (ROOT/f"manifests/{cohort}_trace.jsonl").open("x") as f:
            for row in jsonrows:
                f.write(json.dumps(row)+"\n")
        for target,rs in sorted(groups.items()):
            row=min(rs,key=lambda r:r["draw"])
            tokens=row["tokens"]
            x=torch.tensor([[ar.BOS,*tokens]])
            y=torch.tensor((np.array([row["condition"]])-props["loc"])/props["scale"],dtype=torch.float32)
            h=[]
            b=[]
            branches=[]
            a=model.head.register_forward_pre_hook(lambda _,v:h.append(v[0]))
            b1=model.blocks_2[0].register_forward_pre_hook(lambda _,v:b.append(v[0]))
            b2=model.blocks_1[0].register_forward_hook(lambda _,v,out: branches.append(out[0]))
            full=model(x,prop=y,sym=y.new_zeros((1,7)))[0][0]
            a.remove()
            b1.remove()
            b2.remove()
            nh=h[0][0,-len(full):]
            exit_hidden=model.ln_f(model.linear(torch.cat((branches[0],b[0]),-1)))
            zero=model.head(exit_hidden)[0,-len(full):]
            assert nh.shape==zero.shape[:1]+(96,)
            mask=Masks(C2)
            state=new_state()
            for pos,t in enumerate([*tokens,ar.EOS]):
                allowed=mask.allowed_ids(state,WINDOW-pos)
                if pos%5==0 and allowed:
                    legal=np.zeros(len(TOKENS),dtype=bool)
                    legal[list(allowed)]=True
                    p=torch.zeros(len(TOKENS),dtype=torch.float64)
                    p[list(allowed)]=full[pos,list(allowed)].double().softmax(-1)
                    records.append(dict(cohort=cohort,target=target,row_id=row["row_id"],position=pos,
                                        phase=state.phase,legal=len(allowed),reference=t))
                    for k,v in zip(tensors,(nh[pos],zero[pos],full[pos],p,legal),strict=True):
                        tensors[k].append(np.array(v))
                if pos<len(tokens):
                    state.append(TOKENS[t])
            hist.append(dict(target=target,source=cohort,seq_len=len(tokens)+1))
    np.savez_compressed(ROOT/"build/frozen_readouts.npz",weight=np.array(model.head.weight),**{k:np.stack(v) for k,v in tensors.items()})
    with (ROOT/"build/frozen_readouts.csv").open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(records[0])); w.writeheader();w.writerows(records)
    sources[str(CP)]=sha(CP)
    sources[str(Path(ar.__file__))]=sha(Path(ar.__file__))
    (ROOT/"manifests/historical_input_lock.json").write_text(json.dumps(sources,indent=2)+"\n")
    print(json.dumps(dict(rows=len(records),traces=hist,config=ar.CONFIG,parameters=sum(x.numel() for x in model.parameters()),checkpoint=sha(CP))))
if __name__=="__main__":
    main()
