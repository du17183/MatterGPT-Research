"""Warm-service closed-loop comparisons of trained policies on genuine P96 states."""
from argparse import ArgumentParser
import csv
import hashlib
import json
from pathlib import Path
import pickle
from time import perf_counter,process_time

import numpy as np
from deep_solver import DeepProblem, optimize
from policy import load_policy
from slices.core import SLICES
from stage2_residual import Stage2Residual
from scipy.optimize import least_squares

p=ArgumentParser()
p.add_argument("lab",type=Path)
p.add_argument("offset",type=int)
o=p.parse_args()
lab=o.lab
parser=SLICES(relax_model="none")
policies={f.stem:load_policy(f) for f in sorted((lab/"models").iterdir()) if f.suffix in (".pt",".pickle")}
warm=np.empty((8,17),np.float64)
warm.fill(.01)
for fn in policies.values():
    fn(warm)
    fn(warm)
arms=["trf_jac","full","p2","p4","p8","p16","rho","COMB01","E",*policies]
captures=sorted((lab/"development/capture").glob("c*-capture/state_0.pickle"))
captures=[f for f in captures if int(f.parent.name[1:4])<56]
rows=[]
for count,source in enumerate(captures[o.offset::4]):
    z=pickle.loads(source.read_bytes())
    lo,hi=z["lo"],z["hi"]
    x0=z["x0"]
    k=int(source.parent.name[1:4])
    for method in (arms[count%len(arms):]+arms[:count%len(arms)] if count%2 else list(reversed(arms))):
        eval_runner=[]
        calls=[]
        ctrl=[]
        for repeat in range(2):
            if method=="trf_jac":
                problem=Stage2Residual(parser.func,z["args"])
                t,cpu=perf_counter(),process_time()
                vv=least_squares(problem.fun,x0,jac=problem.jac,bounds=(lo,hi),max_nfev=120,gtol=5e-6,
                                 xtol=1e-9,ftol=1e-9)
                x=vv.x
                trace=dict(success=bool(vv.success),steps=int(vv.nfev))
                counts={"full_n":problem.jac_calls,"value_n":problem.value_calls,"control_s":0.}
                calls.append(0)
                ctrl.append(0.)
            else:
                problem=DeepProblem(parser.func,z["args"])
                aux=policies.get(method)
                elapsed=[]
                proposals=[]
                def model(x):
                    now=perf_counter()
                    flag,out=aux(x)
                    elapsed.append(perf_counter()-now)
                    proposals.append(flag)
                    return flag,out
                t,cpu=perf_counter(),process_time()
                x,trace=optimize(problem,x0,lo,hi,"learned" if aux else method,policy=model if aux else None)
                calls.append(len(elapsed))
                ctrl.append(sum(elapsed))
                counts=problem.stats.copy()
            secs,cores=perf_counter()-t,process_time()-cpu
            raw=float(parser.func(x,*z["args"]))
            eval_runner.append((secs,cores,raw,trace,counts))
        objective=eval_runner[-1][2]
        if not np.isfinite(objective):
            raise RuntimeError("invalid objective")
        failure=not trace["success"] or objective>z["f0"]
        rows.append(dict(case=z["case"],composition=z["composition"],split=z["split"],capture_index=k,
                         arm=method,median_solver_wall_s=float(np.median([r[0] for r in eval_runner])),
                         cpu_core_s=sum(r[1] for r in eval_runner),f0=z["f0"],final_objective=objective,
                         converged=trace["success"],would_require_P96_fallback=failure,full_jacobian=counts["full_n"],
                         residual_calls=counts["value_n"],policy_decisions=float(np.median(calls)),
                         policy_wall_s=float(np.median(ctrl)),total_control_s=counts["control_s"],
                         output_parameters_sha=hashlib.sha256(x.astype("<f8").tobytes()).hexdigest()))
    print(z["case"],flush=True)
out=lab/"development/closed_loop"
out.mkdir(exist_ok=True)
with (out/f"lane{o.offset}.csv").open("w") as f:
    writer=csv.DictWriter(f,list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
