"""Measure Stage 2 on genuine frozen checkpoint inputs, without force-model loading."""
from hashlib import sha256
from pathlib import Path
from time import perf_counter,process_time
import argparse
import collections
import csv
import json
import os
import pickle

import numpy as np
from scipy.optimize import least_squares

from deep_solver import DeepProblem,FEATURES,apply_decision,iterate,optimize
from stage2_residual import Stage2Residual
from trust_steps import bounded_steps
from slices.core import SLICES

p=argparse.ArgumentParser()
p.add_argument("lab",type=Path)
p.add_argument("phase",choices=("profile","counterfactual"))
p.add_argument("--limit",type=int,default=999)
p.add_argument("--offset",type=int,default=0)
p.add_argument("--stride",type=int,default=1)
p.add_argument("--tag",default="")
o=p.parse_args()
e=o.lab
root=e/("development/replay" if o.phase=="profile" else "datasets/counterfactual")
root.mkdir(parents=True,exist_ok=True)
source=e/"development/capture"
parser=SLICES(relax_model="none")
rdir=sorted(source.glob("c*-capture/state_0.pickle"))[o.offset::o.stride][:o.limit]
modes=("trf_jac","prev_periodic","previous","full","secant","p2","p4","p8","p16","rho","A","B","C","D","E","F","G",
       "COMB01","COMB02","COMB03","COMB04","COMB05")
resource=[]
def digest(x):
    return sha256(np.asarray(x,dtype="<f8").tobytes()).hexdigest()

def profile(inp,xd,file):
    args,x0,lo,hi=inp["args"],inp["x0"],inp["lo"],inp["hi"]
    baseline=Stage2Residual(parser.func,args)
    probe=DeepProblem(parser.func,args)
    seed=int(sha256(inp["case"].encode()).hexdigest()[:8],16)
    rng=np.random.default_rng(seed)
    points=[x0,(lo+hi)*.5]+[lo+(hi-lo)*rng.random(len(x0)) for _ in range(3)]
    records=[]
    couplings=[]
    rows=[]
    for pos,x in enumerate(points):
        r=probe.frame(x)
        value,_,_,full=baseline.terms(x,derivatives=True)
        index=np.arange(probe.total)[::3]
        j=probe.exact(x,r)
        sliced=probe.exact(x,r,index)
        metric=probe.exact(x,r,columns="metric")
        relative_value=float(np.linalg.norm(value-r.value)/max(1.,np.linalg.norm(value)))
        relative_j=float(np.linalg.norm(full-j)/max(1.,np.linalg.norm(full)))
        row_delta=float(np.linalg.norm(sliced-j[index])/max(1.,np.linalg.norm(j[index])))
        col_delta=float(np.linalg.norm(metric-j[:,:probe.metric_variables])/max(1.,np.linalg.norm(j[:,:probe.metric_variables])))
        if max(relative_value,relative_j,row_delta,col_delta)>1e-11:
            raise ValueError(f"Derivative identity mismatch {inp['case']} {pos}: {(relative_value,relative_j,row_delta,col_delta)}")
        if pos in (0,1):
            jc=j*(hi-lo)
            h=jc.T@jc
            n=probe.metric_variables
            hh=np.linalg.norm(h[:n,n:])/max(1e-15,np.sqrt(np.linalg.norm(h[:n,:n])*np.linalg.norm(h[n:,n:])))
            condition=float(np.linalg.cond(h+np.eye(len(h))*1e-8))
            couplings.append(dict(at=pos,metric_columns=n,cocycle_columns=len(h)-n,coupling=float(hh),condition=condition,
                                 derivative_relative_error=relative_j,partial_row_error=row_delta,metric_column_error=col_delta))
            for frac in (0.10,0.25,0.50,1.00):
                ix=np.sort(rng.choice(probe.total,max(1,int(probe.total*frac)),replace=False))
                selection=None if frac==1 else ix
                spent=[]
                for _ in range(11):
                    start=perf_counter()
                    probe.exact(x,r,selection)
                    spent.append(perf_counter()-start)
                rows.append(dict(at=pos,fraction=frac,elapsed_s=float(np.median(spent[1:])),
                                 elements=(probe.total if selection is None else len(selection))*len(x0)))
            spent=[]
            for _ in range(11):
                start=perf_counter()
                probe.exact(x,r,columns="metric")
                spent.append(perf_counter()-start)
            rows.append(dict(at=pos,fraction="metric",elapsed_s=float(np.median(spent[1:])),
                             elements=probe.total*probe.metric_variables))
    for mode in modes:
        elapsed=[]
        for rep in range(3):
            t, cpu=perf_counter(),process_time()
            if mode in ("trf_jac","prev_periodic","previous"):
                problem=Stage2Residual(parser.func,args)
                if mode=="trf_jac":
                    q=least_squares(problem.fun,x0,jac=problem.jac,bounds=(lo,hi),method="trf",ftol=1e-9,
                                    xtol=1e-9,gtol=5e-6,max_nfev=120)
                    x=q.x
                    meta=dict(success=bool(q.success),steps=int(q.nfev),branch_changes=None)
                else:
                    x,meta=bounded_steps(problem,x0,lo,hi,"broyden" if mode=="previous" else "periodic")
                ncost=dict(value_n=problem.value_calls,full_n=problem.jac_calls,native_n=problem.native_calls)
            else:
                problem=DeepProblem(parser.func,args)
                x,meta=optimize(problem,x0,lo,hi,mode)
                ncost=problem.stats.copy()
            wall=perf_counter()-t
            core=process_time()-cpu
            value=float(parser.func(x,*args))
            elapsed.append(dict(wall=wall,core=core))
        meta.pop("trace",None)
        records.append(dict(mode=mode,objective=value,median_s=float(np.median([v["wall"] for v in elapsed])),
            cpu_s=sum(v["core"] for v in elapsed),measures=elapsed,cost=ncost,**meta))
    trace={}
    for mode in ("secant","p8","A","E","COMB01"):
        pr=DeepProblem(parser.func,args)
        x,meta=optimize(pr,x0,lo,hi,mode,detail=True)
        trace[mode]=meta["trace"]
    xd.write_text(json.dumps(dict(case=inp["case"],composition=inp["composition"],split=inp["split"],
        state_sha=sha256(file.read_bytes()).hexdigest(),timing=records,coupling=couplings,row_timing=rows,trace=trace),
        allow_nan=False)+"\n")

def counterfactual(inp,xd,file):
    args,x0,lo,hi=inp["args"],inp["x0"],inp["lo"],inp["hi"]
    pr=DeepProblem(parser.func,args)
    states=[]
    state_seen=set()
    def admit(d):
        identity=(digest(d.state.x),digest(d.state.jac),digest(d.xnew))
        if identity not in state_seen and (d.state.age or d.iteration in (0,1)):
            state_seen.add(identity)
            states.append(d)
    for policy in ("p4","p8","C"):
        pr=DeepProblem(parser.func,args)
        optimize(pr,x0,lo,hi,policy,record=admit)
    if len(states)>20:
        states=[states[i] for i in np.unique(np.linspace(0,len(states)-1,20).astype(int))]
    payload=[]
    sha_file=sha256(file.read_bytes()).hexdigest()
    for i,d in enumerate(states):
        horizon=min(6,d.budget)
        if horizon<2:
            continue
        model_frame_before=digest(d.state.frame.value)
        full_replay=digest(d.candidate.value)
        activated=bool(d.toggled.size)
        runs={}
        for select in (("reuse","full") if i%2==0 else ("full","reuse")):
            trial=[]
            endpoint=[]
            for rep in range(3):
                counter=DeepProblem(parser.func,args)
                check=counter.frame(d.state.x)
                check_trial=counter.frame(d.xnew)
                assert digest(check.value)==model_frame_before and digest(check_trial.value)==full_replay
                # The evaluation already happened before the action and is not charged here.
                t=perf_counter()
                state=apply_decision(counter,d,select,"p4")
                obj=state.frame.value@state.frame.value
                end,m=iterate(counter,state,lo,hi,"p4",horizon)
                wall=perf_counter()-t
                final=counter.original(end.x)
                trial.append(dict(seconds=wall,final_objective=final,initial_objective=obj,
                                  success=m["success"],rejects=m["rejected"]-state.rejected,counts=counter.stats))
                endpoint.append(digest(end.x))
            assert len(set(endpoint))==1
            runs[select]=dict(wall=float(np.median([x["seconds"] for x in trial])),
                              objective=trial[0]["final_objective"],success=trial[0]["success"],
                              count=trial[0]["counts"],raw=trial,endpoint=endpoint[0])
        minimum=min(v["objective"] for v in runs.values())
        scale=max(abs(minimum),1e-6)
        for v in runs.values():
            excess=max(0.,(v["objective"]-minimum)/scale)
            # Bad actions leave a materially inferior objective in an equal horizon.
            v["quality_risk"]=bool(excess>.005)
            v["risk_adjusted_seconds"]=v["wall"]+min(.015,.015*excess/.005)
        feats=np.asarray((*d.state.features[-7:],d.feature))
        history=np.zeros((8,len(FEATURES)))
        history[-len(feats):]=feats
        state_fp=sha256((digest(d.state.x)+digest(d.state.jac)+digest(d.xnew)+full_replay+
                         repr((d.state.age,d.state.radius,d.rho,d.budget,d.state.streak))).encode()).hexdigest()
        payload.append(dict(case=inp["case"],split=inp["split"],composition=inp["composition"],
            state_id=f"{inp['case']}-s{i:02d}",state_fingerprint=state_fp,input_sha=sha_file,
            replay_identical=True,age=d.state.age,branch=activated,horizon=horizon,features=history.tolist(),
            history_len=len(feats),feature_names=FEATURES,actions=runs))
    xd.write_text(json.dumps(payload,allow_nan=False)+"\n")

for f in rdir:
    started,core=perf_counter(),process_time()
    inp=pickle.loads(f.read_bytes())
    dev=inp["split"]
    if (o.phase=="profile" and dev not in ("D_dev","D_branch_pool")) or (o.phase=="counterfactual" and dev=="D_branch_pool"):
        continue
    output=root/f"{f.parent.name}.json"
    if output.is_file():
        continue
    if not np.isclose(parser.func(inp["x0"],*inp["args"]),inp["f0"],rtol=1e-12,atol=1e-12):
        raise ValueError("Restored frozen objective changed")
    if o.phase=="profile":
        profile(inp,output,f)
    else:
        counterfactual(inp,output,f)
    row=dict(case=inp["case"],split=dev,wall_s=perf_counter()-started,cpu_core_s=process_time()-core)
    resource.append(row)
    print(json.dumps(row),flush=True)
if resource:
    with (root/f"resources_{o.tag or os.getpid()}.csv").open("w") as fp:
        writer=csv.DictWriter(fp,list(resource[0]))
        writer.writeheader()
        writer.writerows(resource)
