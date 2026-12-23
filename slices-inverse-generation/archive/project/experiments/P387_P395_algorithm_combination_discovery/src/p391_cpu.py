"""Gold anchoring on new training prefixes, absolutely no Student update."""
import csv
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import torch

from common_s01 import input_comp
from shared import OUT,EX,read,csvrows,table as csvwrite,sha

P=EX/"P376_P380_m01_two_step_marginal_supervision"
D=OUT/"P391_MTP_combination"
sys.path.insert(0,str(P/"src"))
import probability_audit as q


def main():
    import os
    allowed=sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0,set(allowed[-2:]))
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    prior=csvrows(P/"P376_stratified_probability_validation/P376_Prefix_Manifest.csv")
    forbidden={r["group"] for r in prior}
    forbidden.update(r["group"] for r in read(EX/"P371_P375_historical_mtp_reassessment/evidence/two_step_marginal.json"))
    previous=csvrows(EX/"P381_P386_workload_aware_heterogeneous_scheduling/M01_GoldAnchor_CPU_Sidecar/new_prefix_manifest.csv")
    forbidden.update(r["group"] for r in previous)
    compounds={input_comp(r["original_slices"]) for r in prior+previous}
    originals={r["Group_ID"]:r for r in csvrows(q.TRAIN_CSV)}
    keep=q.get
    q.get=lambda split:[r for r in keep(split) if r["group"] not in forbidden and
                        input_comp(originals[r["group"]]["SLICES"]) not in compounds]
    q.STAGE=D
    g=q.Grammar(q.STOI)
    masks=q.Masks(g)
    panel=q.make_panel(g,masks)
    out=[]
    weights=[]
    cost=[]
    for phase in q.PHASES:
        fresh=[(r,s) for r,s in panel if r["phase"]==phase and r["gold_second"] is not None][:16]
        assert len(fresh)==16,phase
        weights.extend(fresh)
    assert all(r["group"] not in forbidden for r,s in weights)
    assert len({r["group"] for r,s in weights})==len(weights)
    assert sha(q.TEACHER)==q.TEACHER_SHA
    teacher=q.teacher()
    with torch.inference_mode():
        for row,s in weights:
            t0=perf_counter()
            seq=row["prefix"]
            a=row["allowed"]
            first,tm1=q.gather(teacher,[(seq,row["energy"],row["system"])],1)
            p1=q.probs(first[0],a)
            bs=q.branch_states(s,a,row["remaining"],masks)
            logits,tm2=q.gather(teacher,[(seq+[j],row["energy"],row["system"]) for j in a if j!=q.EOS],48)
            it=iter(logits)
            marg=np.zeros(q.VOC)
            gp=None
            for j in a:
                if j==q.EOS:
                    pp=np.zeros(q.VOC);pp[q.EOS]=1.
                else:
                    pp=q.probs(next(it),bs[j][1])
                if j==row["gold_first"]:gp=pp
                marg+=p1[j]*pp
            assert gp is not None and abs(marg.sum()-1)<1e-10
            gid=row["gold_second"]
            cost.append(dict(id=row["id"],phase=row["phase"],branches=len(a),logical_rows=1+len(logits),
                fwd_calls=len(tm1)+len(tm2),forward_s=sum(x["seconds"] for x in tm1+tm2),wall_s=perf_counter()-t0))
            protect=row["phase"] in ("header","atoms_declare")
            fits={"B3_marginal":1.0,"B4_fixed_anchor":.25,
                  "B5_state_anchor":.25 if protect else .50,
                  "B6_gated":.50 if not protect and len(a)>1 else 0.}
            for policy,alpha in fits.items():
                v=(1-alpha)*gp+alpha*marg
                tv=float(np.abs(v-gp).sum()/2)
                assert abs(tv-alpha*float(np.abs(marg-gp).sum()/2))<1e-12
                zz=v[v>0]
                out.append(dict(id=row["id"],phase=row["phase"],group=row["group"],policy=policy,alpha=alpha,
                    gold_path=float(gp[gid]),marginal=float(marg[gid]),anchor=float(v[gid]),delta=float(v[gid]-gp[gid]),
                    severe_drop=gp[gid]>=.5 and v[gid]<=.05, tv_to_gold=tv,tv_to_marginal=float(np.abs(v-marg).sum()/2),
                    kl_gold_to_anchor=q.kl(gp,v),kl_anchor_to_gold=q.kl(v,gp),entropy=float(-np.dot(zz,np.log(zz)))))
    csvwrite(D/"P391_Gold_Anchor_Results.csv",out)
    csvwrite(D/"P391_Teacher_Cost.csv",cost)
    csvwrite(D/"new_prefix_manifest.csv",[r for r,_ in weights])
    print(len(weights),"fresh and composition-separated",len(out),"rows",flush=True)
    assert not torch.cuda.is_initialized()


if __name__=="__main__":
    main()
