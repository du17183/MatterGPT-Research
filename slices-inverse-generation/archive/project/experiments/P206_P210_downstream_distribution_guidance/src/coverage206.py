from collections import defaultdict,Counter
import json,csv
import numpy as np
from scipy.stats import nct,t
from data189 import dump,write_csv
from paths206 import D,REPORT,P195,P200
from stats200 import stats
from data206 import SPLITS

a=json.loads((D/"union_dataset.json").read_text())
group=defaultdict(list)
for r in a:
    group[r["target_id"],r["composition"]].append(r)
x=[]
for (tar,chem),rr in group.items():
    n=len(rr)
    prop=np.array([[r["E"],r["B"]] for r in rr],float)
    valid=prop[np.isfinite(prop).all(1)]
    er,br=np.std(valid,axis=0,ddof=1) if len(valid)>1 else (None,None)
    x.append(dict(target_id=tar,composition=chem,split=rr[0]["split"],n=n,n_R=sum(r["R"] for r in rr),
         n_measured=len(valid),n_J=sum(r["J"] for r in rr),rep_std_E=er,rep_std_B=br))
write_csv(REPORT/"P206_Repeated_Group_Statistics.csv",x)
tails=np.array([[abs(r["E"]-r["target_E"]),abs(r["B"]-r["target_B"])] for r in a if r["E"] is not None and r["B"] is not None])
o=list(csv.DictReader((REPORT/"P206_Oracle_Upper_Bound.csv").open()))
clustering=defaultdict(list)
for q in o:
    clustering[int(q["output_slots"]),q["target"]].append(float(q["oracle_delta"]))
dump(D/"conditional_coverage.json",dict(requests=len(a),unique_exact_request=len({r["request_id"] for r in a}),
     comp=len({r["composition"] for r in a}),groups=len(group),targets=len({r["target_id"] for r in a}),
     valid=sum(r["R"] for r in a),measured=len(tails),joint=sum(r["J"] for r in a),
     repeat_observed=sum(r["n"]>1 for r in x),repeat_measured=sum(r["rep_std_E"] is not None for r in x),
     median_repeated_std_E=float(np.median([r["rep_std_E"] for r in x if r["rep_std_E"] is not None])),
     median_repeated_std_B=float(np.median([r["rep_std_B"] for r in x if r["rep_std_B"] is not None])),
     error_quantiles=np.quantile(tails,[.10,.5,.90,.95],axis=0).tolist(),
     negative=sum(r["B"]<0 for r in a if r["B"] is not None),
     zero=sum(r["B"]==0 for r in a if r["B"] is not None),
     oracle={str(k):stats([float(np.mean(v)) for (j,_),v in clustering.items() if j==k]) for k in (1,3,4,8)}))

old=json.loads((P195/"data/P197_MatterGPT_Fair_Comparison_pool_stats.json").read_text())
new=list(csv.DictReader((P200/"P200_composition_topology_factorial/P200_Factorial_Experiment.csv").open()))
sds={}
b=defaultdict(dict)
for z in old:
    if z["task"]=="B" and z["selection"]=="RAW" and z["arm"] in ("D3","AR_C2"):
        b[z["comp_group"]][z["arm"]]=z["qualified_unique"]
sds["P197"]=(len(b),float(np.std([t["D3"]-t["AR_C2"] for t in b.values()],ddof=1)))
b=defaultdict(dict)
for z in new:
    if z["mode"]=="RAW" and z["arm"] in ("N0","N1"):b[z["target"]][z["arm"]]=float(z["q_rate"])
sds["P205"]=(len(b),float(np.std([t["N1"]-t["N0"] for t in b.values()],ddof=1)))
out=[]
for scope,(groups,sd) in sds.items():
    for delta in (.03,.05,.08):
        for alpha in (.05,.05/3):
            def power(N):
                cutoff=t.ppf(1-alpha/2,N-1)
                nc=np.sqrt(N)*delta/sd
                return nct.sf(cutoff,N-1,nc)+nct.cdf(-cutoff,N-1,nc)
            feas=next(n for n in range(8,3000) if power(n)>=.8)
            for n in (64,96,128):
                out.append(dict(history=scope,n_old_targets=groups,paired_sd=sd,delta=delta,alpha=alpha,
                    planned_n=n,power=float(power(n)),n_for_80pct=feas,requests_two_arm_three_seed=2*3*n*8,
                    status="ASSUMPTION_CONDITIONAL_PLANNING"))
write_csv(REPORT/"P210_Formal_Confirmation_Power.csv",out)
print("coverage and prospective planning complete",flush=True)
