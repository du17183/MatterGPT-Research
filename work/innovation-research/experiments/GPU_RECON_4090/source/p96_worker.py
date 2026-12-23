"""Replay the real P96 geometry with an isolated Stage 2 hook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import pickle
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter, process_time

import numpy as np
from scipy.optimize import least_squares, lsq_linear

p=ArgumentParser()
for name in ("repo","upstream","experiment","force_s","force_l","input","output"):
    p.add_argument(name,type=Path)
p.add_argument("arm")
p.add_argument("index",type=int)
a=p.parse_args()
out=a.output.resolve()
out.mkdir(parents=True,exist_ok=False)
job=json.loads(a.input.read_text())[a.index]
if not job.get("native_parse",True) or job.get("status","EOS")!="EOS":
    (out/"receipt.json").write_text(json.dumps(dict(case=job.get("request_id"),arm=a.arm,status=job.get("status"),skip=True))+"\n")
    sys.exit(0)

assert os.environ["CUDA_VISIBLE_DEVICES"]==""
os.environ.update(SLICES_DEVICE="cpu",HF_HUB_OFFLINE="1",SLICES_MODEL_CACHE=str(out/"nequip"),
                  SLICES_NEQUIP_MODEL_S=str(a.force_s),SLICES_NEQUIP_MODEL_L=str(a.force_l))
repo=a.repo
project=repo/"archive/project"
archive=project/"experiments"
sys.path[:0]=[str(next(archive.glob("P443_*/scripts"))),str(Path(__file__).resolve().parent)]
from frozen_generation import stage_dirs
from frozen_physics import S_SHA,L_SHA,sha
assert sha(a.force_s)==S_SHA and sha(a.force_l)==L_SHA
stage_dirs(repo,a.upstream)
sys.path.insert(0,str(archive/"P30_constrained_curriculum/src"))
f=next(archive.glob("P401_P406_*"))
early=repo/"archive/early/20261121_compute-1_sli2cry_p6/src"
order=next(archive.glob("P314_P337_*"))
reducer=next(archive.glob("P348_P352_*"))
sys.path[:0]=[str(d) for d in (f/"src",f/"P403_physical_evaluation_budget",early,reducer/"src",
             next(archive.glob("P343_P347_*"))/"src",next(archive.glob("P338_P342_*"))/"src",order/"src")]
for owner,name in ((reducer,"batch_reduce"),(order,"ordered_stage2")):
    binary=owner/"build"/f"{name}.so"
    binary.parent.mkdir(exist_ok=True)
    if not binary.exists():
        temp=binary.with_suffix(f".{os.getpid()}.so")
        subprocess.run(["gcc","-O3","-shared","-fPIC","-fno-fast-math","-ffp-contract=off",
                        owner/"src"/f"{name}.c","-o",temp],check=True)
        temp.replace(binary)

from slices import core
from reconstruction_backend import ReconstructionBackend,CpuGeometry
from objective_budget_validated import run_fit
from stage2_residual import Stage2Residual
from trust_steps import bounded_steps
from pymatgen.core import Structure
from pymatgen.analysis.structure_matcher import StructureMatcher

began,cpu=perf_counter(),process_time()
backend=ReconstructionBackend(out)
backend.geometry=CpuGeometry(out,backend.config)
decoder=backend.geometry.original.DECODER
solver=core.fmin_l_bfgs_b
stages=[]
case=job.get("request_id",job.get("structure_group"))
arm=a.arm

def bridge(fn, x0, **opt):
    started=perf_counter()
    res=Stage2Residual(fn,opt["args"])
    lo,hi=np.asarray(opt["bounds"]).T
    x0=np.clip(x0,lo,hi)
    r,signature,active,jac=res.terms(x0,derivatives=True)
    fit=dict(initial_objective=res.scalar(x0),initial_residual_norm_sq=float(r@r),active_pairs_initial=active,
             nvar=x0.size,residual_count=r.size,metric_variables=res.metric_variables,upper_lower_width_min=float(np.min(hi-lo)))
    rng=np.random.default_rng(446+a.index)
    probe=[x0,(lo+hi)*.5]+[lo+rng.random(len(lo))*(hi-lo) for _ in range(10)]
    errs=[]
    for x in probe:
        r0=res.fun(x)
        original=res.scalar(x)
        errs.append(abs((r0@r0)-original)/max(1.,abs(original)))
    fit["residual_consistency_points"]=len(probe)
    fit["residual_max_relative_error"]=max(errs)
    mid=(lo+hi)*.5
    direction=rng.normal(size=lo.size)
    direction/=np.linalg.norm(direction)
    h=1e-6
    r_mid,s_mid,_,jmid=res.terms(mid,derivatives=True)
    plus,s_plus,*_=res.terms(np.clip(mid+h*direction,lo,hi))
    minus,s_minus,*_=res.terms(np.clip(mid-h*direction,lo,hi))
    if s_mid==s_plus==s_minus:
        fd=(plus-minus)/(2*h)
        fit["directional_jacobian_relative_error"]=float(np.linalg.norm(jmid@direction-fd)/max(1.,np.linalg.norm(fd)))
    if max(errs)>1e-12 or fit.get("directional_jacobian_relative_error",0)>1e-5:
        raise ValueError(f"Stage 2 residual parity failure: {fit}")
    if os.environ.get("P96_SCREEN_EXPORT")=="1":
        np.savez_compressed(out/f"linearization_{len(stages)}.npz",jacobian=jmid,residual=r_mid,x=mid,
            lower=lo,upper=hi,metric_count=res.metric_variables,dim=res.ndim,
            cocycle_inverse=res.inverse[:,len(res.cycle):],metric_standard=res.standard)
    fit["parity_probe_wall_s"]=perf_counter()-started
    started=perf_counter()
    res.value_calls=res.jac_calls=res.native_calls=0
    res.jac_setup=None
    if arm=="capture":
        packet={"args":opt["args"],"x0":x0,"lo":lo,"hi":hi,"f0":fit["initial_objective"],
                "case":case,"split":job.get("split"),"composition":job.get("composition"),
                "row":len(stages),"input":job.get("identity_sha256")}
        with (out/f"state_{len(stages)}.pickle").open("wb") as stream:
            pickle.dump(packet,stream,protocol=5)
    if arm == "gpu_endpoint":
        candidates=json.loads(Path(os.environ["P96_GPU_STAGE2_POINTS"]).read_bytes())
        point=candidates.get(case) if len(stages)==0 else None
        digest=lambda vec:sha256(np.asarray(vec,dtype="<f8").tobytes()).hexdigest()
        verified=bool(point and point["x0_sha"]==digest(x0) and point["bounds_sha"]==digest(np.stack((lo,hi))) and
                      abs(point["f0"]-fit["initial_objective"]) <= 1e-10*max(1.,abs(point["f0"])))
        eligible=False
        if verified:
            trial=np.asarray(point["x"])
            eligible=bool(np.isfinite(trial).all() and trial.shape==x0.shape and
                          ((trial>=lo)&(trial<=hi)).all() and point["internal_stop"] and
                          point["projected_gradient"]<=1e-4*(1+np.sqrt(abs(point["fx"]))))
        if eligible:
            value=res.scalar(trial)
            residual,signature,active,jacobian=res.terms(trial,derivatives=True)
            eligible=bool(np.isfinite(value) and value<=fit["initial_objective"] and
                          abs(value-point["fx"])<=1e-9*max(1.,abs(value)) and
                          abs(value-residual@residual)<=1e-9*max(1.,abs(value)))
        if eligible:
            x=trial
            info=dict(grad=2*(jacobian.T@residual),nit=0,funcalls=1,task="GPU_ENDPOINT_AUDIT",warnflag=0)
            fit.update(f_end=value,fallback=False,gpu_endpoint_verified=True,gpu_fingerprint_verified=verified)
        else:
            x,value,info,history=run_fit(fn,x0,opt,decoder,"native_original",solver,case,out,False,len(stages))
            if history["failure"]:
                raise RuntimeError(history["failure"])
            fit.update(history,fallback=True,gpu_endpoint_verified=False,gpu_fingerprint_verified=verified)
    elif arm in ("native","b3","hard_b3","capture"):
        tag={"native":"native_serial","b3":"native_original","hard_b3":"hard_original","capture":"native_original"}[arm]
        x, value, info, historical=run_fit(fn,x0,opt,decoder,tag,solver,case,out,os.environ.get("N14_B3_TRACE")=="1",len(stages))
        fit.update(historical)
        if historical["failure"] is not None:
            raise RuntimeError(historical["failure"])
    else:
        if arm.startswith("deep_"):
            from deep_solver import DeepProblem, optimize
            from policy import load_policy
            options=arm.removeprefix("deep_")
            detail=os.environ.get("N14_DETAIL","")=="1"
            model_path=os.environ.get("N14_CONTROLLER")
            if options.startswith("learned_"):
                label=options.removeprefix("learned_")
                suffix=".pickle" if label.startswith(("Logistic_","ExtraTrees_")) else ".pt"
                model_path=str(a.experiment/"models"/f"{label}{suffix}")
                options="learned"
            policy=load_policy(Path(model_path)) if options=="learned" and model_path else None
            model=DeepProblem(fn,opt["args"])
            if options in ("trf_slots","trf_rows"):
                from trf_updates import solve_trf_updates
                x,extra=solve_trf_updates(model,x0,lo,hi,options=="trf_rows")
            else:
                x,extra=optimize(model,x0,lo,hi,options,detail=detail,policy=policy)
            extra["deep_costs"]=model.stats
        elif arm in ("trf_fd","trf_jac"):
            choice=res.jac if arm=="trf_jac" else "2-point"
            answer=least_squares(res.fun,x0,jac=choice,bounds=(lo,hi),method="trf",ftol=1e-9,xtol=1e-9,gtol=5e-6,
                                 max_nfev=max(1,min(120,15000//(len(x0)+1))) if arm=="trf_fd" else 120)
            x=answer.x
            extra=dict(success=bool(answer.success),steps=int(answer.nfev),exit_message=answer.message,optimality=answer.optimality)
        elif arm=="varpro":
            nm=res.metric_variables
            cross=res.groups[:,None]!=res.groups[None,:]
            relative_cross=np.max(np.abs(res.standard[cross]),initial=0.)/np.max(np.diag(res.standard))
            eligible=bool(relative_cross<=1e-14 and not res.covered.size)
            inner_calls=0
            if eligible:
                def reduce_metric(z):
                    nonlocal inner_calls
                    base=np.concatenate((x0[:nm],z))
                    values,_,_,j=res.terms(base,derivatives=True)
                    matrix=j[:,:nm]
                    target=matrix@base[:nm]-values
                    solution=lsq_linear(matrix,target,bounds=(lo[:nm],hi[:nm]),tol=1e-10)
                    inner_calls+=1
                    return np.concatenate((solution.x,z))
                outer=least_squares(lambda z:res.fun(reduce_metric(z)),x0[nm:],bounds=(lo[nm:],hi[nm:]),
                                    method="trf",max_nfev=30,ftol=1e-9,xtol=1e-9,gtol=5e-6)
                x=reduce_metric(outer.x)
            else:
                outer=least_squares(res.fun,x0,jac=res.jac,bounds=(lo,hi),method="trf",max_nfev=120,
                                    ftol=1e-9,xtol=1e-9,gtol=5e-6)
                x=outer.x
            extra=dict(success=bool(outer.success),steps=int(outer.nfev),exit_message=outer.message,
                       separable_metric_eligible=eligible,cross_group_standard_ratio=float(relative_cross),inner_solves=inner_calls)
        else:
            x,extra=bounded_steps(res,x0,lo,hi,arm)
        measured=dict(residual_calls=res.value_calls,jacobian_calls=res.jac_calls,native_guard_calls=res.native_calls)
        value=res.scalar(x)
        r,_,active,jac=res.terms(x,derivatives=True)
        grad=2*(jac.T@r)
        info=dict(grad=grad,nit=extra["steps"],funcalls=measured["residual_calls"]+measured["native_guard_calls"]+1,
                  task=str(extra.get("exit_message","PROJECTED_STEPS")),warnflag=int(not extra["success"]))
        fit.update(extra,**measured,f_end=value,residual_end_sq=float(r@r),active_pairs_final=active)
        if os.environ.get("P96_EXTERNAL_FALLBACK")=="1" and (not extra["success"] or not np.isfinite(value)
                or value>fit["initial_objective"] or abs(value-r@r)>1e-12*max(1.,abs(value))):
            x,value,info,fallback=run_fit(fn,x0,opt,decoder,"native_original",solver,case,out,False,len(stages))
            if fallback["failure"]:
                raise RuntimeError(fallback["failure"])
            fit.update(fallback=True,fallback_b3=fallback,fallback_native_terminal=float(value))
        else:
            fit["fallback"]=False
    fit["hook_solver_wall_s"]=perf_counter()-started
    if os.environ.get("N14_PRE_RELAX")=="1":
        np.savez_compressed(out/f"optimizer_parameters_{len(stages)}.npz",x0=x0,x=x,lo=lo,hi=hi)
    fit["final_parameters_sha256"]=sha256(np.asarray(x,dtype="<f8").tobytes()).hexdigest()
    stages.append(fit)
    return x,value,info

if os.environ.get("N14_PRE_RELAX")=="1":
    for hook in ("relax","relax_large_cell1","relax_large_cell2"):
        original=getattr(decoder,hook)
        def save_pre(structure,*args,_original=original,_hook=hook,**kwargs):
            (out/f"before_{_hook}.json").write_text(json.dumps(structure.as_dict())+"\n")
            return _original(structure,*args,**kwargs)
        setattr(decoder,hook,save_pre)
core.fmin_l_bfgs_b=bridge
try:
    result=backend.reconstruct(job.get("slices",job.get("raw")),seed=job.get("reconstruction_seed",446000+a.index),
                               index=0,folder=out/"p96",required_eos=True)
finally:
    core.fmin_l_bfgs_b=solver
events=backend.geometry.observer.events
parsed=None
if result["cif"]:
    s=Structure.from_file(result["cif"])
    parsed=dict(composition=s.composition.reduced_formula,atoms=len(s),volume=s.volume)
native_input=job.get("slices",job.get("raw"))
record=dict(case=case,index=a.index,arm=arm,input_sha256=sha256(native_input.encode()).hexdigest(),
            input_composition=job.get("target_composition",job.get("composition")),
            full_wall_s=perf_counter()-began,python_cpu_s=process_time()-cpu,
            result=result,parsed=parsed,stages=stages,events=events)
def convert(x):
    return x.tolist() if hasattr(x,"tolist") else str(x)
(out/"receipt.json").write_text(json.dumps(record,indent=2,default=convert)+"\n")
print(a.arm,case,result["status"],round(record["full_wall_s"],3),
      [(x.get("f_end"),round(x.get("hook_solver_wall_s",0.),3)) for x in stages],flush=True)
