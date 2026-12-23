"""Use only previous paired targets to estimate joint power under locked margins."""
import numpy as np
import sys
from scipy.stats import norm
from core159 import *
from analysis159 import METRICS

s=ROOT/"S6_quality_noninferiority"
extended=sys.argv[1:]==["extended"]
q=list(csv_rows(P159/"P159D_generation_quality/quality_cpu/Per_Target_Quality.csv"))
d={(j["target"],j["arm"],j["selection"]):j for j in q}
targets=sorted({r["target"] for r in q})
old={r["target_id"]:r for r in read(P159/"manifests/selected_targets.json")}
a=np.array([[float(d[i,"B1",level][k]) for level,k in METRICS] for i in targets])
b=np.array([[float(d[i,"B3",level][k]) for level,k in METRICS] for i in targets])
delta=b-a
delta[:,-1]=(b[:,-1]-(b[:,-1].mean()/a[:,-1].mean())*a[:,-1])/a[:,-1].mean()+b[:,-1].mean()/a[:,-1].mean()-1
mu=delta.mean(axis=0)
margin=np.asarray([.02]*6+[.05])
sds=delta.std(axis=0,ddof=1)
z=norm.ppf(1-.05/(2*14))
v=[]
for j,(stage,m) in enumerate(METRICS):
    for label,expect in (("zero",0.),("historical_point",mu[j])):
        gap=margin[j]+expect
        need=int(np.ceil(((z+norm.ppf(.8))*sds[j]/gap)**2)) if gap>0 else None
        v.append(dict(level=stage,metric=m,scale="relative" if j==6 else "absolute",n_history=len(a),
             sd=sds[j],historical_mean=mu[j],margin=-margin[j],scenario=label,effect=expect,n_per_composition=need))
if not extended:table(s/"Sample_Size_By_Metric.csv",v)
blocks=defaultdict(list)
for i,t in enumerate(targets):
    y=old[t]
    blocks[(y["size_stratum"],y["property_stratum"],y["high_density"],y["high_multiedge"])].append(i)
blocks=[np.asarray(a) for a in blocks.values()]
u=np.random.default_rng(159602)
jr=[]
for n in ((4608,5120,5632,6144,7168,8192) if extended else (128,256,384,512,768,1024,1280,1536,2048,3072,4096)):
    w=np.asarray([len(h) for h in blocks])*n/len(targets)
    sz=np.floor(w).astype(int)
    at=np.argsort(-(w-sz))[:n-int(sz.sum())]
    sz[at]+=1
    dev=np.zeros((3000,7))
    for ix,nn in zip(blocks,sz):
        for j in range(0,3000,150):
            q=delta[u.choice(ix,(150,nn),replace=True)]
            dev[j:j+150]+=(q.sum(axis=1)-nn*delta[ix].mean(axis=0))/n
    ci=z*sds/np.sqrt(n)
    for label,exp in (("zero",np.zeros(7)),("historical_point",mu)):
        passes=(dev+exp-ci>=-margin)
        rr=dict(n=n,scenario=label,simulations=3000,joint_power=np.mean(passes.all(axis=1)))
        rr.update({f"power_{level}_{m}":np.mean(passes[:,j]) for j,(level,m) in enumerate(METRICS)})
        jr.append(rr)
table(s/("Joint_Stratifed_Extended_Power.csv" if extended else "Joint_Stratifed_Bootstrap_Power.csv"),jr)
cut=next((int(x["n"]) for x in jr if x["scenario"]=="zero" and x["joint_power"]>=.8),None)
save(MAN/("power_extended.json" if extended else "power.json"),dict(ZeroDiff_First_Grid_n_for80=cut,n_prior=len(targets),grid=jr,
     adequate_at_cap=any(r["n"]==256 and r["scenario"]=="zero" and r["joint_power"]>=.8 for r in jr),
     modeled_interval="Bonferroni normal thresholds on stratum preserving multivariate bootstrap noise",
     confirmation_label="INCONCLUSIVE if n required exceeds execution cap",history_sha=sha(P159/"P159D_generation_quality/quality_cpu/Per_Target_Quality.csv")))
print("80% joint power n",cut,flush=True)
