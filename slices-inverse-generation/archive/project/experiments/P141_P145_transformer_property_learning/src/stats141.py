"""Paired target-cluster decision statistics, kept separate from training and selection."""
from collections import defaultdict
import numpy as np

from p141core import DATA, MAN, SUB, csv_rows, read, save, table

ARMS = {
    142:("T01_Continuous",("T01_MLE","T01_NCE","T01_Fixed"),"joint"),
    143:("T02_Event",("T02_MLE","T02_K2","T02_Fixed"),"joint_unique"),
    144:("T03_Weighted",("T03_SFT","T03_RWSFT","T03_DPO"),"joint"),
}
QUAL=("valid","eform_hit","gap_hit","joint","unique_ratio","geometry")
ALL=(*QUAL,"joint_unique","eform_error_mean","gap_error_mean","fallback","nearest","cluster_coverage","native","normalized_mean_error","p0_error_mean","p0_hit")
SESOI=.03
LIMITS={"geometry":-.05,**{x:-.02 for x in QUAL if x!="geometry"}}


def to_rows(path):
    out=[]
    for r in csv_rows(path):
        z=dict(r)
        for k in ALL:
            z[k]=float(r[k]) if r.get(k) not in ("",None) else None
        out.append(z)
    return out


def compare(rows,lhs,rhs,level,number=3):
    by=defaultdict(dict)
    for r in rows:
        if r["selection"]==level and r["arm"] in (lhs,rhs):
            by[(r["composition"],r["target"])][r["arm"]]=r
    if not by or any(set(d)!={lhs,rhs} for d in by.values()):raise ValueError((lhs,rhs,level))
    # Every target appears in exactly one independent composition group. If a repeated
    # composition appears in future runs, aggregate matched end points inside group.
    out={}
    for metric in ALL:
        src=defaultdict(list)
        for (c,t),d in by.items():
            a,b=d[lhs][metric],d[rhs][metric]
            if a is not None and b is not None:src[c].append((a,b))
        values=np.array([np.array(x).mean(0) for x in src.values()])
        if not len(values):continue
        dif=values[:,0]-values[:,1]
        gen=np.random.default_rng(141145)
        samples=gen.integers(len(dif),size=(20000,len(dif)))
        sims=dif[samples].mean(1)
        ci=np.quantile(sims,[.025,.975]).tolist()
        ci_fam=np.quantile(sims,[.025/number,1-.025/number]).tolist()
        alt=(dif+.05*values[:,1]) if metric=="geometry" else dif-float(LIMITS.get(metric,0))
        safety=float(np.quantile(alt[samples].mean(1),.05/len(QUAL)))
        out[metric]=dict(n=len(values),left=float(values[:,0].mean()),right=float(values[:,1].mean()),
            delta=float(dif.mean()),ci=ci,family_ci=ci_fam,noninferiority_lcb_above_margin=safety,
            win=int((dif>1e-12).sum()),tie=int((abs(dif)<=1e-12).sum()),loss=int((dif<-1e-12).sum()))
    return dict(level=level,left=lhs,right=rhs,metrics=out,targets=len(by))


def decision(rows,left,ctrl,primary):
    # Effects of the method on the raw generator must persist against the strong controls.
    scientific=[compare(rows,left,b,"RAW",len(ctrl)) for b in ctrl]
    system=[compare(rows,left,b,"D4",2) for b in ("DUAL_CENTER","CURRENT_C2")]
    passed=lambda z:z["metrics"][primary]["delta"]>=SESOI and z["metrics"][primary]["family_ci"][0]>0
    protect=lambda z:all(z["metrics"][a]["noninferiority_lcb_above_margin"]>=-1e-12 for a in QUAL)
    g1=all(passed(x) for x in scientific)
    g2=all(passed(x) and protect(x) for x in system)
    status="PILOT_GO" if g1 and g2 else "CONDITIONAL_GO" if g1 else "STOP"
    return dict(status=status,gate1=g1,gate2=g2,primary=primary,minimum_positive_effect=.03,estimated_on="seed 42 -> 14142, first 12 historical-Discovery role targets",
          comparisons=scientific+system+[compare(rows,left,b,"D2",len(ctrl)+2) for b in (*ctrl,"DUAL_CENTER","CURRENT_C2")],
          system_quality_pass={x["right"]:protect(x) for x in system},formal_confirmation="NOT_RUN")


def main():
    stage=DATA/"gpu_discovery"
    rows=to_rows(stage/"per_target_metrics.csv")
    all_=[]
    for phase,(a,b,m) in ARMS.items():
        x=decision(rows,a,b,m)
        save(SUB[phase]/"pilot_decision.json",x)
        results=[]
        for c in x["comparisons"]:
            for metric,v in c["metrics"].items():
                results.append(dict(selection=c["level"],lhs=c["left"],rhs=c["right"],metric=metric,**v))
        table(SUB[phase]/"Paired_Metrics.csv",results)
        all_+= [dict(direction=f"T0{phase-141}",**r) for r in results]
    table(stage/"all_paired_metrics.csv",all_)
    alternate(rows)


def alternate(rows=None):
    if rows is None:rows=to_rows(DATA/"gpu_discovery/per_target_metrics.csv")
    p=compare(rows,"T03_Weighted_pool","T03_DPO_pool","RAW",1)
    table(SUB[144]/"alternate_pair_selection_comparison.csv",
          (dict(arm_left=p["left"],arm_right=p["right"],metric=k,**v) for k,v in p["metrics"].items()))


if __name__=="__main__":main()
