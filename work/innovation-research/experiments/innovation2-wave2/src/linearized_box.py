"""Conservative residual lower bounds for sub-boxes of real P96 linearizations."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path

import numpy as np


def lower_bound(j,r,lo,hi):
    p=np.maximum(j,0)
    m=np.minimum(j,0)
    left=r+p@lo+m@hi
    right=r+p@hi+m@lo
    distance=np.maximum(np.maximum(left,-right),0)
    return float(distance@distance)


def main():
    ap=ArgumentParser()
    ap.add_argument("samples",type=Path)
    ap.add_argument("out",type=Path)
    a=ap.parse_args()
    a.out.mkdir(parents=True)
    rows=[]
    rng=np.random.default_rng(481075)
    for f in sorted(a.samples.glob("d*/linearization_0.npz")):
        snap=np.load(f,allow_pickle=False)
        j,r=snap["jacobian"],snap["residual"]
        lo,hi=snap["lower"]-snap["x"],snap["upper"]-snap["x"]
        incumbent=float(r@r)
        for trial in range(32):
            low=.025*(hi-lo)
            center=lo+rng.uniform(.025,.975,size=lo.shape)*(hi-lo)
            a0,b0=center-low,center+low
            level=lower_bound(j,r,a0,b0)
            points=a0+rng.random((100,len(lo)))*(b0-a0)
            val=np.sum((points@j.T+r)**2,axis=1)
            ok=float(val.min())>=level-1e-9*max(1.,abs(level))
            assert ok and not (level>incumbent and np.min(val)<incumbent)
            rows.append(dict(case=f.parent.name,box=trial,objective_at_frozen_incumbent=incumbent,
                             certified_linear_lower=level,min_100_draws=float(val.min()),
                             can_prune_linear_box=level>incumbent,consistency=ok))
    with (a.out/"073_linearized_box.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
    (a.out/"scope.json").write_text(json.dumps(dict(cases=len({x["case"] for x in rows}),boxes=len(rows),
        real_input="archived Jacobian and residual at a true reconstruction linearization",
        domain="affine surrogate. No nonlinear P96 rejection, rounding-safe interval implementation or CIF outcome claimed.",
        samples_per_box=100),indent=2)+"\n")


if __name__=="__main__":
    main()
