"""Find active-pair kinks on real boxed P96 inputs and perturb across them."""
import argparse
import csv
import pickle
from pathlib import Path
import sys
import numpy as np
import torch

p=argparse.ArgumentParser()
for name in ("upstream","inputs","out"):
    p.add_argument(name,type=Path)
a=p.parse_args()
sys.path.insert(0,str(a.upstream/"src"))
from slices.core import SLICES
from gpu_stage2 import Batch,Packet
from stage2_residual import Stage2Residual
torch.set_num_threads(1)
torch.backends.cuda.matmul.fp32_precision="ieee"
s=SLICES(relax_model="none")
rng=np.random.default_rng(515)
rows=[]
for path in sorted(a.inputs.glob("pool_*/*/state_0.pickle")):
    with path.open("rb") as stream:
        capture=pickle.load(stream)
    exact=Stage2Residual(s.func,capture["args"])
    pack=Packet(capture,exact)
    if not len(pack.arrays["cutoff"]):
        continue
    lo,hi=capture["lo"],capture["hi"]
    start=capture["x0"]
    base=np.linalg.norm(pack.arrays["v0"] + pack.arrays["dv"] @ start,axis=1)
    cutoff=pack.arrays["cutoff"]
    for _ in range(16):
        end=lo+rng.random(len(lo))*(hi-lo)
        other=np.linalg.norm(pack.arrays["v0"] + pack.arrays["dv"] @ end,axis=1)
        change=np.flatnonzero((base < cutoff) != (other < cutoff))
        if len(change):
            break
    else:
        continue
    idx=int(change[0])
    def margin(point):
        v=pack.arrays["v0"][idx]+pack.arrays["dv"][idx]@point
        return np.linalg.norm(v)-cutoff[idx]
    bottom,top=0.,1.
    below_start=margin(start)<0
    for _ in range(46):
        mid=(bottom+top)*.5
        if (margin(start+mid*(end-start))<0)==below_start:
            bottom=mid
        else:
            top=mid
    edge=(bottom+top)*.5
    for name,dtype in (("fp64",torch.float64),("fp32",torch.float32)):
        batch=Batch([pack],dtype,"cuda")
        for delta in (-1e-5,-1e-7,-1e-9,0.,1e-9,1e-7,1e-5):
            x=start+(edge+delta)*(end-start)
            value,signature,_,jac=exact.terms(x,derivatives=True)
            target=torch.tensor([x],device="cuda",dtype=dtype)
            r,j,sig,_=batch.eval(target)
            q=len(value)-len(cutoff)+idx
            rows.append(dict(case=capture["case"],pair=idx,precision=name,margin_A=margin(x),delta=delta,
                active_native=bool(value[q]!=0),active_gpu=bool(sig[0,-len(cutoff)+idx]),native_r=value[q],
                gpu_r=float(r[0,q]),jacobian_rel=float(np.linalg.norm(j[0,q].double().cpu().numpy()-jac[q])/max(1.,np.linalg.norm(jac[q])))))
    if len(rows)>=224:
        break
assert rows
with a.out.open("w") as stream:
    wr=csv.DictWriter(stream,fieldnames=list(rows[0]))
    wr.writeheader()
    wr.writerows(rows)
