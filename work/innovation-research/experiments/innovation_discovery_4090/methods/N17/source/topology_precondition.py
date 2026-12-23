"""Compare block topology and diagonal preconditioners on real P96 Jacobians."""
import csv
from pathlib import Path
import sys
from time import perf_counter,process_time
import numpy as np
from scipy.linalg import cho_factor,cho_solve
from scipy.sparse.linalg import LinearOperator,cg

src,out=map(Path,sys.argv[1:])
out.mkdir(exist_ok=True)
rows=[]
for file in sorted(src.glob("d*/linearization_0.npz")):
    a=np.load(file)
    j,r=a["jacobian"],a["residual"]
    d=a["upper"]-a["lower"]
    m=int(a["metric_count"])
    topology=a["cocycle_inverse"]
    J=j*d
    h=J.T@J
    b=-(J.T@r)
    regularization=max(1e-10,1e-7*np.max(h.diagonal()))
    h.flat[::len(h)+1]+=regularization
    base_diag=np.diag(h).copy()
    cone=topology.T@topology
    norm=np.sqrt(np.maximum(np.diag(cone),1e-15))
    cone=cone/(norm[:,None]*norm[None,:])
    corr=np.kron(cone,np.eye(int(a["dim"])))
    target=np.diag(base_diag)
    s=np.sqrt(base_diag[m:])
    target[m:,m:]=s[:,None]*(.75*corr+.25*np.eye(len(s)))*s[None,:]
    reference=np.linalg.solve(h,b)
    for arm in ("none","diagonal","topology"):
        start,cpu=perf_counter(),process_time()
        fact=cho_factor(target) if arm=="topology" else None
        states=[]
        precond=None
        if arm=="topology":
            precond=LinearOperator(h.shape,matvec=lambda v:cho_solve(fact,v))
        if arm=="diagonal":
            precond=LinearOperator(h.shape,matvec=lambda v:v/base_diag)
        x,exit_code=cg(h,b,M=precond,rtol=1e-9,atol=0.,maxiter=200,callback=lambda _:states.append(1))
        wall,cpu=perf_counter()-start,process_time()-cpu
        vals=dict(input=file.parent.name,variables=len(b),arm=arm,iterations=len(states),exit=exit_code,
                  relative_residual=np.linalg.norm(h@x-b)/max(1e-15,np.linalg.norm(b)),
                  delta_from_direct=np.linalg.norm(x-reference)/max(1e-15,np.linalg.norm(reference)),
                  wall_s=wall,cpu_core_s=cpu)
        rows.append(vals)
with (out/"paired_cg.csv").open("w") as f:
    w=csv.DictWriter(f,list(rows[0]))
    w.writeheader()
    w.writerows(rows)
