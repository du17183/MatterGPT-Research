"""Paired native reconstructions plus fixed-coordinate archived GFN-FF diagnostics."""
import itertools
import math
import os
import resource
import warnings
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from pymatgen.core import Structure
from scipy.linalg import eigvalsh
from scipy.optimize import fmin_l_bfgs_b

from common124 import *
from ident124 import design, metric_vec, unvec, groups, nearest, matrix_receipt
from f_alignment121 import translation_residual
from structure121 import make_matcher,pair
from common121 import pbc_distance
from slices.core import SLICES

ARMS=("B0_stage1","B1_native_replay","B2_P6_analytic_replay","B3_full_wrong_chart",
      "B4_full_correct_chart","E_endpoint","E_endpoint_multiplicity","E_labels_only","E_pairmean")
PHYS_ARMS=ARMS[:5]
ARCHIVE_METRICS=P123/"data/GFN_archived_diagnostic.csv"
P6_DATA=SIX/"optimization/optimize_raw.jsonl"

def coords(x):return np.array([s["abc"] for s in x["sites"]])
def to_dict(h,sy,f):
    return Structure(h,sy,f).as_dict()

def geometry(f,h,sy,y,hy):
    matcher=make_matcher(False)
    a=Structure(h,sy,f)
    b=Structure(hy,sy,y)
    fit,asym=pair(b,a,matcher)
    hit=matcher.get_rms_dist(b,a) if fit else None
    mine=pbc_distance(f,h);vd=float(a.volume/len(f)); cd=float(np.linalg.cond(h))
    return dict(spd_error=float(np.sqrt(np.mean(np.log(eigvalsh(spd(h),spd(hy)))**2))),
                pbc_fractional_rms=float(np.sqrt(np.mean(translation_residual(f-y)**2))),
                double_match=fit,match_asym=asym,strict_match_rms_normalized=float(hit[0]) if hit else None,
                nearest_A=mine,volume_A3_per_atom=vd,condition_h=cd,geometry_pass=bool(.75<=mine and 2<=vd<=150 and cd<=100))

def closest(A,b,S):
    return np.linalg.lstsq(A,b-A@S,rcond=1e-8)
def regression(start_F,start_H,tag,A,target):
    q=time.perf_counter(); cpu=time.process_time()
    base=metric_vec(spd(start_H))
    update,_,rank,ss=closest(A,target,base)
    G=unvec(base+update)
    lam=eigvalsh(G)
    valid=bool(np.all(lam>1e-8) and lam.max()/lam.min()<=1e4)
    h=np.linalg.cholesky(G) if valid else start_H.copy()
    projected=float(np.linalg.norm(A.T@(A@(base+update)-target)))
    result=time.perf_counter()-q;cpu_dt=time.process_time()-cpu
    record=dict(arm=tag,objective="one_step_squared_edge_length",solver="numpy_lstsq_SVD_minimum_norm_rcond1e-8",
               optim_iterations=1,fg_evals=0,fonly_evals=0,converged=valid,
               fallback=not valid,wall_s=result,cpu_s=cpu_dt,dim=6,rank=int(rank),
               condition_design=float(ss[0]/ss[rank-1]) if rank else None,
               initial_sq_residual=float(np.sum((A@base-target)**2)),
               unconstrained_final_sq_residual=float(np.sum((A@(base+update)-target)**2)),
               final_sq_residual=float(np.sum((A@metric_vec(spd(h))-target)**2)),
               max_steps=1,ls_rank_rcond=1e-8,lst_sq_stationarity=projected,
               output_min_G_eigen=float(lam.min()),min_G_eigen_gate=1e-8,cond_G_gate=1e4,
               returned_H=h.tolist(),returned_F=start_F.tolist())
    return h,start_F,record

def lbfgs(native,m,args,opt,x0,tag):
    pass_grad=tag=="B2_P6_analytic_replay"
    lo,hi=np.array(opt["bounds"]).T
    init=float(native.func(x0,*args))
    started=time.perf_counter()
    c0=time.process_time()
    func=m.analytic if pass_grad else lambda x:native.func(x,*args)
    opts=dict(opt);opts["approx_grad"]=not pass_grad
    x,v,info=fmin_l_bfgs_b(func,x0,**opts)
    sec=time.perf_counter()-started; cpu=time.process_time()-c0
    val,grad=m.analytic(x);d,z,g=m.unpack(x);h=np.linalg.cholesky(g)
    f=m.s@(m.c+m.t@z)
    project=float(np.linalg.norm(x-np.clip(x-grad,lo,hi),np.inf))
    rec=dict(arm=tag,objective="native_Stage2",solver="L-BFGS-B_analytic" if pass_grad else "L-BFGS-B_forward_difference",
                wall_s=sec,cpu_s=cpu,fg_evals=info["funcalls"] if pass_grad else 0,
                fonly_evals=0 if pass_grad else info["funcalls"],optim_iterations=info["nit"],
                converged=info["warnflag"]==0,opt_task=str(info["task"]),dim=len(x),
                original_initial_obj=init,original_final_obj=float(native.func(x,*args)),
                analytic_native_abs_objective_gap=abs(val-float(native.func(x,*args))),
                projected_grad_native=project,max_steps=opt["maxiter"],maxfun=opt["maxfun"],factr=opt["factr"],pgtol=opt["pgtol"],
                epsilon_fd=None if pass_grad else opt["epsilon"],maxls=opt["maxls"],returned_H=h.tolist(),
                returned_F=f.tolist(),solution_x=x.tolist())
    return h,f,rec

def run(item):
    ctx,r,src,gauge,o,p3,stageinfo=item
    mid=r["id"]; inp=ctx["input"];q=inp["kwargs"]
    args=tuple(np.asarray(v) if i in {2,5,6,15,20} else v for i,v in enumerate(q["args"]))
    f=np.asarray(r["F0"]); h=np.asarray(r["H0"]); k=np.asarray(gauge["native_k"])
    Fraw=f-k
    e,t=split_edges(gauge["native_rows"]);sy=r["symbols"]
    raw=Graph.from_edges(sy,gauge["native_rows"])
    assert sha_file_path_consistency(r,inp)
    p6=BANNER
    assert isinstance(p6,SLICES)
    m=GeometryObjective(args);x0=np.array(inp["start"],dtype=float)
    opt={k:v for k,v in q.items() if k!="args"}
    original_x=np.asarray(inp["end"])
    of=coords(inp["stage2"]);oh=np.asarray(r["H1"])
    _,z,_=m.unpack(x0)
    false_arcs=geom(f,e,t);true_arcs=geom(Fraw,e,t)
    error=float(np.max(np.abs((m.c+m.t@z-true_arcs)@h)))
    if error>1e-8:
        raise ValueError(f"stage1 arc/source mismatch {mid} {error}")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fy,hy,reference=reference_chart(src,r,raw)
    qref=geom(fy,e,t)
    target=np.diag(args[2]).copy()
    lref=np.linalg.norm(qref@hy,axis=1)
    if not np.all(np.isfinite(target)) or (target<0).any() or len(target)!=len(e):
        raise ValueError("missing/invalid original squared edge targets")
    init_mismatch=float(np.sqrt(np.mean((np.sqrt(target)-lref)**2)))
    stage1=geometry(f,h,sy,fy,hy)
    native1=geometry(of,oh,sy,fy,hy)
    latest={};diags=[]
    baseline=dict(arm="B0_stage1",objective="no_new_optimization",solver="archived_GFN_initial",fg_evals=0,fonly_evals=0,
                  optim_iterations=0,converged=None,dim=0,wall_s=0.,cpu_s=0.,recorded_native_stage1_s=r["stage1_s"],
                  original_initial_obj=float(p6.func(x0,*args)),returned_H=h.tolist(),returned_F=f.tolist())
    latest["B0_stage1"]=(h,f,baseline)
    native_arms=ARMS[1:3] if int(digest(mid)[:8],16)%2 else ARMS[1:3][::-1]
    for tag in native_arms:latest[tag]=lbfgs(p6,m,args,opt,x0,tag)
    a=design(true_arcs);aw=design(false_arcs)
    slots,ix=groups(e)
    short=nearest(Fraw,h,slots)
    # Endpoint-only has no target image identity. Target sequence uses one fixed first row;
    # this is a deliberately strong saved-target auxiliary, not the native objective.
    one=[ii[0] for ii in ix]
    apr=design(short);scale=np.sqrt([len(ids) for ids in ix]); yrep=target[one]
    amean=np.array([a[ii].mean(0) for ii in ix]);bmean=np.array([target[ii].mean() for ii in ix])
    variants={"B3_full_wrong_chart":(aw,target),"B4_full_correct_chart":(a,target),
         "E_endpoint":(apr,yrep),"E_endpoint_multiplicity":(apr*scale[:,None],yrep*scale),
         "E_labels_only":(design(t),target),"E_pairmean":(amean,bmean)}
    for kk in ARMS[3:]:
        aa,bb=variants[kk]
        latest[kk]=regression(f,h,kk,aa,bb)
    oldscore={k:float(p3[k]) for k in ("orig","stage2","B4_all","B3_mean_equation","B2_representative")}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for typ in ARMS:
            hp,fp,rec=latest[typ]
            ge=geometry(fp,hp,sy,fy,hy)
            rec.update(ge,id=mid,fold=r["fold"],z=r["symbols"],original_graph_raw_sha=r["raw_sha"],reference_cif_sha=r["cif_sha"],
                stage1_dict_sha=digest(json.dumps(inp["stage1"],sort_keys=True)), stage2_dict_sha=digest(json.dumps(inp["stage2"],sort_keys=True)),
                init_H=h.tolist(),init_F=f.tolist(),n_atoms=len(f),n_edges=len(e),amp_numerical_raw_stage1_error_A=error,
                gfn_minus_real_length_rms_A=init_mismatch,native_change_cell_spd=geometry(f,oh,sy,fy,hy)["spd_error"]-
                stage1["spd_error"],native_periodic_coord_change=float(np.sqrt(np.mean(translation_residual(of-f)**2))),
                old_B0_SPD=oldscore["orig"],old_B1_SPD=oldscore["stage2"],old_GFN_B4_SPD=oldscore["B4_all"],
                old_stage3_force_archive=(stageinfo["arms"].get("B0") or {}).get("max_force"),
                old_stage3_energy_archive=(stageinfo["arms"].get("B0") or {}).get("energy_eV_atom"))
            if typ=="B4_full_correct_chart":
                rec["vs_P123_SPD_abs_diff"]=abs(rec["spd_error"]-oldscore["B4_all"])
            if typ in native_arms:
                rec["x_max_delta_hist_native"]=float(np.max(abs(np.array(rec["solution_x"])-original_x)))
                if typ=="B2_P6_analytic_replay":
                    ar=Structure.from_dict(o["endpoint"])
                    xx=to_dict(hp,sy,fp)
                    rec["agrees_historical_P6_structure"]=pair(ar,Structure.from_dict(xx),make_matcher(False))[0]
                    rec["historical_P6_solver_s"]=o["optimizer_wall_s"]
                    rec["historical_P6_nfev"]=o["fg_eval"]
            diags.append(rec)
    return diags,dict(id=mid,old_original_stage2=inp["stage2"],source_SLICES=src["SLICES"],ref_cif_sha=r["cif_sha"],
                  raw_edges=gauge["raw_edges"],tree_edges=gauge["native_tree_rows"],params=inp["kwargs"],
                  target_squared=target.tolist(),truth_edge_A=lref.tolist())

def sha_file_path_consistency(r,inp):
    f=coords(inp["stage1"]);h=np.array(inp["stage1"]["lattice"]["matrix"])
    return np.allclose(f,r["F0"],rtol=0,atol=1e-11) and np.allclose(spd(h),spd(np.asarray(r["H0"])),rtol=0,atol=1e-8)

BANNER=None
def main():
    global BANNER
    start=time.perf_counter()
    assert load(ROOT/"data/A_receipt.json")["pass_gate"] and load(ROOT/"data/C_receipt.json")["n"]==495
    BANNER=SLICES(relax_model="none")
    a={r["id"]:r for r in journal(I01/"data/aligned.jsonl")}
    b={r["id"]:r for r in journal(AMFR/"cohort.jsonl")}
    c={r["id"]:r for r in journal(ROOT/"data/gauge_records.jsonl.gz")}
    d={r["id"]:r for r in journal(P6_DATA) if r["arm"]=="B2" and r["status"]=="FINISHED"}
    f={r["id"]:r for r in records(ARCHIVE_METRICS)}
    m={r["id"]:r for r in journal(AMFR/"full_det_stage3.jsonl")}
    ctx=journal(INPUT)
    jobs=[(r,a[r["id"]],b[r["id"]],c[r["id"]],d[r["id"]],f[r["id"]],m[r["id"]]) for r in ctx]
    out=[];bb=[]
    with ProcessPoolExecutor(max_workers=4) as ex:
        for r,k in ex.map(run,jobs,chunksize=2):
            bb.append(k);out.extend(r)
    with gzip.open(ROOT/"data/48_mechanism_records.jsonl.gz","wt") as stream:
        for r in out:stream.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")
    with gzip.open(ROOT/"data/48_targets_identity.jsonl.gz","wt") as stream:
        for r in bb:stream.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")
    B4=[r for r in out if r["arm"]=="B4_full_correct_chart"]
    save(ROOT/"data/DE_receipt.json",dict(rows=len(out),graphs=len(bb),
      b4_max_P123_difference=max(r["vs_P123_SPD_abs_diff"] for r in B4),
      b4_better_P123_stage1=sum(r["spd_error"]<r["old_B0_SPD"] for r in B4),
      max_stage1_arc_error=max(r["amp_numerical_raw_stage1_error_A"] for r in B4),
      runtime=time.perf_counter()-start,gpu_h=0))
    print("P124 D/E",len(out),flush=True)
if __name__=="__main__":main()
