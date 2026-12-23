"""Conditional state contrasts on fixed tapes, with supervision availability audited."""
from collections import defaultdict
import json
import numpy as np
import torch
from conditional import D,load_inputs,load_model,fail_guard
from data189 import seed,dump,sha,write_csv
from generation import Engine


@torch.inference_mode()
def main():
    dev=torch.device("cpu")
    fail_guard(dev)
    engine=Engine(dev)
    a,clean,y,allowed,_=load_inputs(dev)
    panel=json.loads((D/"generation_panels.json").read_text())["selection"]
    result=[]
    mismatch=[]
    for step in (3000,6000,12000):
        net,digest=engine.load("D1",step)
        for q in panel:
            k=q["row"]
            given=a[k:k+1].repeat(4,1)
            real=clean[k:k+1].repeat(4,1,1)
            mask=allowed[k:k+1].repeat(4,1,1)
            rng=torch.Generator().manual_seed(seed("state audit",q["id"]))
            order=torch.randint(1,17,(4,210,27),generator=rng)
            keep=torch.ones((4,2))
            base=engine.properties(q["e"],q["b"])[:4]
            known=mask.clone()
            xt=torch.where(mask,2,0).long()
            for t in range(16,0,-1):
                rt=torch.full((4,),t/16)
                train_hidden=order.le(t)&mask
                train_xt=torch.where(train_hidden,2,real.long())
                assert torch.equal(xt.eq(2),train_hidden)
                reveal=order.eq(t)&known
                window=min(int((16-t)*3/16),2)
                yy,_=net(given,xt,rt,base,keep)
                prob=yy.sigmoid()
                uniform=torch.rand(xt.shape,generator=rng)
                nxt=torch.where(reveal,(uniform<prob).long(),xt)
                if t in (16,13,10,7,4,1):
                    selected=(~train_hidden)&mask
                    bad=(xt.ne(real.long())&selected).sum((1,2))
                    for i in range(4):
                        mismatch.append(dict(checkpoint=step,sha=digest,composition=q["composition"],
                            target=q["id"],step=t,draw=i,observed=int(selected[i].sum()),
                            observed_disagreements=int(bad[i]),
                            train_positive=int((train_xt[i]==1).sum()),reverse_positive=int((xt[i]==1).sum()),
                            exact_partial_targets=bool(bad[i]==0)))
                    for source,state in [("forward_corrupt",train_xt),("reverse",xt)]:
                        z0,_=net(given,state,rt,base,keep)
                        p0=z0.sigmoid()
                        for p in q["properties"][1:3]:
                            targets=engine.properties(p["e"],p["b"])[:4]
                            z1,_=net(given,state,rt,targets,keep)
                            p1=z1.sigmoid()
                            active=state.eq(2)
                            j=0 if p["name"]=="E" else 1
                            delta=targets[:,j]-base[:,j]
                            vals=(p1-p0)*active
                            norm=active.sum((1,2)).clamp_min(1)
                            for i in range(4):
                                result.append(dict(checkpoint=step,target=q["id"],composition=q["composition"],
                                    step=t,window=window,axis=p["name"],state_source=source,
                                    support=p["support"],draw=i,cond_std_change=float(delta[i]),
                                    probability_mean_absolute=float(vals[i].abs().sum()/norm[i]),
                                    expected_edge_count_change=float(vals[i].sum())))
                xt=nxt
    write_csv(D/"P198_same_state_timestep.csv",result)
    write_csv(D/"P198_rollout_vs_training.csv",mismatch)
    cells=defaultdict(list)
    for r in mismatch:
        cells[(r["checkpoint"],r["step"])].append(r)
    dump(D/"P198_supervision_gate.json",dict(contrasts=len(result),matched_states=len(mismatch),cells=[
        dict(checkpoint=k[0],step=k[1],rows=len(rows),compatible=sum(x["exact_partial_targets"] for x in rows),
             mean_mismatch=float(np.mean([x["observed_disagreements"] for x in rows])),
             reverse_positive=float(np.mean([x["reverse_positive"] for x in rows])),
             train_positive=float(np.mean([x["train_positive"] for x in rows])))
        for k,rows in sorted(cells.items())],
        interpretation="Observed bit disagreement measures train/reverse state shift at the same mask. Exact partial target only counts the paired reference, not other possible completions."))


if __name__=="__main__":
    main()
