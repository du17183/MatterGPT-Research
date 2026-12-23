"""Summarize intervention gates without mixing checkpoint selection and fresh targets."""
from collections import Counter,defaultdict
from itertools import product
import csv
import json
import numpy as np
from analyze import interval,slopes,read,rows
from data189 import write_csv,dump,sha
from conditional import R,D

REPORT=R/"reports"


def residual():
    v=read(D/"P198_residual_receipt.json")
    assert not v["gate"]
    out=[dict(axis=axis,**m,status="DATA_BLOCKED",
              decision="within-composition residual estimability gate failed") for axis,m in v["metrics"].items()]
    out.append(dict(axis="A3 training and generation",status="NOT_RUN",decision="offline gate was not met"))
    write_csv(REPORT/"P198_Residual_Conditioning_Results.csv",out)


def rollout():
    v=read(D/"P198_supervision_gate.json")
    out=[dict(s,status="DIAGNOSTIC",final_D1_selected=s["checkpoint"]==12000) for s in v["cells"]]
    out.append(dict(status="DATA_BLOCKED",
       reason="Paired exact-reference compatible states are rare after reveal. Frozen absorbing sampler cannot correct a wrongly committed observed bit. No certified alternative clean target on those real reverse states."))
    out.append(dict(status="NOT_RUN",reason="No defensible rollout target for training full model"))
    write_csv(REPORT/"P198_Rollout_Aware_Results.csv",out)


def adjust_holm(p):
    order=np.argsort(p)
    corrected=np.full(len(p),np.nan)
    running=0
    for i,j in enumerate(order):
        running=max(running,(len(p)-i)*p[j])
        corrected[j]=min(1.,running)
    return corrected


def timing():
    stage="p198_time_all"
    v=slopes(stage)
    partners={(x["comp"],x["axis"],x["phase"]):x for x in v}
    all_comp=defaultdict(set)
    raw=defaultdict(list)
    for r in rows(D/stage/"raw.jsonl"):
        raw[r["comp_group"],r["axis"],r["phase"]].append(int(r["status"]=="ACCEPTED"))
        all_comp[r["axis"]].add(r["comp_group"])
    result=[]
    for axis in ("E","B"):
        for phase in (0,1,2):
            qq=[(partners[c,axis,None],partners[c,axis,phase]) for c in sorted(all_comp[axis])]
            pairs=[(a,b) for a,b in qq if b["support"]=="interpolation" and
                   a["own"] is not None and b["own"] is not None]
            vals=np.array([b["own"]-a["own"] for a,b in pairs])
            vl=interval(vals)
            p=1.
            if len(vals)>=5:
                flips=np.array(list(product((-1,1),repeat=len(vals))))
                p=float(np.mean((flips*vals).mean(1)>=vals.mean()-1e-12))
            rr=interval([np.mean(raw[b["comp"],axis,phase])-np.mean(raw[a["comp"],axis,None]) for a,b in qq])
            stage_abs=interval([b["own"] for _,b in pairs])
            all_time=interval([a["own"] for a,_ in pairs])
            cross=interval([b["cross"]-a["cross"] for a,b in pairs if a["cross"] is not None and b["cross"] is not None])
            result.append(dict(axis=axis,phase=phase,supported_paired=len(vals),valid_requests=rr[3]*8,
                  stage_slope=stage_abs[0],all_time_slope=all_time[0],delta_slope=vl[0],lo=vl[1],hi=vl[2],
                  stage_positive_fraction=float(np.mean([b["own"]>0 for _,b in pairs])) if pairs else None,
                  p_exact_one_sided=p,raw_valid_delta=rr[0],raw_valid_lo=rr[1],raw_valid_hi=rr[2],
                  cross_delta=cross[0],cross_lo=cross[1],cross_hi=cross[2]))
    holm=adjust_holm([q["p_exact_one_sided"] for q in result])
    passing=[]
    for r,p in zip(result,holm,strict=True):
        r["holm_p"]=float(p)
        passed=(r["supported_paired"]>=5 and r["lo"] is not None and r["lo"]>0
          and r["stage_positive_fraction"]>=2/3 and r["holm_p"]<=.05 and r["raw_valid_delta"]>=-.02)
        r["status"]="MECHANISM_GATE_PASS" if passed else "GATE_NOT_MET"
        if passed:passing.append(r)
    write_csv(REPORT/"P198_Timestep_Guidance_Results.csv",result+[
         dict(axis="B4 training",status="PENDING_IF_PASSED" if passing else "NOT_RUN")])
    dump(D/"P198_timestep_gate.json",dict(eligible=passing,all=result,raw_groups=len(v),
        minimum_supported=5,bootstraps=20000,p_adjustment="Holm, six prespecified directional sign-randomization contrasts"))
    print(result,flush=True)


if __name__=="__main__":
    import sys
    {"residual":residual,"rollout":rollout,"timing":timing}[sys.argv[1]]()
