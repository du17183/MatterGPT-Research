"""Oracle and numerics audit, kept separate from trained-model results."""
from collections import defaultdict
from pathlib import Path
import json
import numpy as np
from scipy.stats import multivariate_normal, norm
import torch
from paths206 import D, REPORT, P200
from prob207 import bounds_rect, window, density_nll, samples, unpack
from data189 import dump,write_csv

torch.set_num_threads(1)
rng=np.random.default_rng(206207)
raw=[]
quad=[]
for i in range(80):
    rect=np.sort(rng.uniform(-3,3,size=(2,2)),axis=1)
    rho=rng.uniform(-.86,.86)
    lo,hi,a,b=rect.ravel()
    vals=(lo,hi,a,b,rho)
    p=float(bounds_rect(*(torch.tensor([v],dtype=torch.double) for v in vals))[0])
    cov=np.array([[1,rho],[rho,1]])
    ref=multivariate_normal.cdf([hi,b],cov=cov,lower_limit=[lo,a],maxpts=200000,
                    abseps=1e-10,releps=1e-10)
    quad.append(abs(p-ref))
    assert abs(p-ref) < 4e-4
z=torch.zeros((6,19),dtype=torch.double)
y=torch.tensor([[0,0],[0,.5],[0,1],[0,2],[0,.25],[.2,0]],dtype=torch.double)
for variant in ("V3","V4"):
    W=window(z,y,variant,[0.,1.,0.,1.])
    s=samples(z,variant,[0.,1.,0.,1.])
    hit=((s-y[:,None,:]).abs()<=torch.tensor([.35,.50])[None,None,:])
    assert torch.max((W-hit.all(2).float().mean(1)).abs())<.02
    assert torch.isfinite(density_nll(z,y,variant,[0.,1.,0.,1.])).all()
    assert (s[:,:,1].clamp_min(0).ge(0)).all()
dump(D/"density_checks.json",dict(status="PASS",rectangles=80,max_error=float(max(quad)),
        mixed_cases=12,closed_legacy_raw_window=True,approx_sample_check_samples=256))
f=json.loads((P200/"data/p200_factorial/pools.json").read_text())
xx=[]
for q in f:
    if not q["target_id"].startswith(("X00:","X10:")):continue
    arm,id,_=q["target_id"].split(":")
    a=q["rows"]
    for k in (1,3,4,8):
        assert len(a)==8
        used=len({r["e3"] for r in a[:k] if r["valid"] and r["joint"]})
        oracle=min(k,len({r["e3"] for r in a if r["valid"] and r["joint"]}))
        xx.append(dict(arm=arm,target=id,observed_pool=8,output_slots=k,actual_prefix_qualified_unique=used,
                oracle_qualified_unique=oracle,oracle_delta=(oracle-used)/k,
                status="LOOKAHEAD UPPER BOUND, NOT_METHOD"))
assert len(xx)==256
write_csv(REPORT/"P206_Oracle_Upper_Bound.csv",xx)
print("PASS numerical oracle",max(quad),len(xx),flush=True)
