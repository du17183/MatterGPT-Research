"""Native reverse-communication audit and quality-checked solver comparisons."""
import csv
import gzip
import json
from collections import Counter,defaultdict
from pathlib import Path
from time import perf_counter,process_time
from threading import local
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.optimize import fmin_l_bfgs_b,minimize
from pymatgen.core import Structure
from pymatgen.analysis.structure_matcher import StructureMatcher
from slices.core import SLICES
from replay import ROOT,STAGE
from algebra import OrderedTree
from geometry import GeometryObjective

OUT=ROOT/"P340_lbfgsb_gfnff_algorithm_analysis"
ARMS=("native","D01","P6_vector","P6_joint","P6_diagonal","trust_constr_probe")
def write(name,r):
    cols=list(dict.fromkeys(k for row in r for k in row))
    with (OUT/name).open("w",newline="") as f:
        w=csv.DictWriter(f,cols);w.writeheader();w.writerows(r)
def load_trace(root):
    return json.loads(gzip.open(root/"solver_trace.json.gz","rt").read())
def args_array(p):
    a=list(p)
    for k in (2,5,6,15,20):a[k]=np.asarray(a[k],dtype=float)
    return a
def original_xyz(args,x):
    s=SLICES(relax_model="none")
    g,z=s.convert_params(x,args[0],args[7]-1,args[19],args[20])
    A=args[6]@(np.vstack((args[5],z)) if z is not None else args[5])
    return g,s.get_coordinates(A,args[7],args[8],args[9])
def pg(x,g,lo,hi):return float(np.linalg.norm(x-np.clip(x-g,lo,hi),np.inf))
def ratio(a):
    good=a[np.isfinite(a)&(a>0)]
    return float(good.max()/good.min()) if len(good) else None
def geom(x,args):
    g,z=original_xyz(args,x)
    return Structure(np.linalg.cholesky(g),args[16],z)
def compare_geom(a,b):
    same=True
    ca=np.asarray(a.lattice.matrix);cb=np.asarray(b.lattice.matrix)
    x=a.frac_coords;y=b.frac_coords
    delta=x-y-np.rint(x-y)
    cell=float(np.max(np.abs(ca-cb)))
    displacement=float(np.linalg.norm(delta@ca,axis=1).max())
    if cell!=0 or displacement!=0:
        sm=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=False,scale=False,attempt_supercell=False)
        same=bool(sm.fit(a,b,symmetric=True))
    return dict(symmetric_structure_match=same,max_cart_displacement_A=displacement,max_cell_entry_diff_A=cell,
                same_stage2_geometry=cell==0 and displacement==0)
def inspect_case(r,t):
    args=args_array(t["args"])
    model=GeometryObjective(args)
    s=SLICES(relax_model="none")
    bounds=np.asarray(t["opts"]["bounds"])
    lo,hi=bounds.T
    k=len(bounds)-3*(args[7]-1)
    telemetry=[]
    for endpoint,x in [("initial",np.clip(np.array(t["x0"]),lo,hi)),("terminal",np.array(t["output"]["x"]))]:
        da,features=model.sparse_metrics(x)
        branch=model.branch_signature(x)
        gn_cond=ratio(da)
        fg,ag=model.analytic(x)
        f=s.func(x,*args)
        h=3e-6
        results=[]
        for step in (h,h/2):
            vals=[]; crossing=0
            for i in range(len(x)):
                left=x.copy();right=x.copy()
                left[i]=max(lo[i],x[i]-step);right[i]=min(hi[i],x[i]+step)
                if not np.array_equal(model.branch_signature(left),branch) or not np.array_equal(model.branch_signature(right),branch):crossing+=1
                delta=right[i]-left[i]
                vals.append((s.func(right,*args)-s.func(left,*args))/delta if delta else 0.)
            results.append((np.array(vals),crossing))
        ga,gb=results[0][0],results[1][0]
        norm=float(np.linalg.norm(gb))
        err=float(np.linalg.norm(ag-gb)/max(norm,1e-20))
        fd_drift=float(np.linalg.norm(ga-gb)/max(norm,1e-20))
        # Compare exact geometry support across one-dimensional stencil moves.
        arc=a0=None
        reference_g,reference_z=original_xyz(args,x)
        w=0;ncoords=0
        involved=set(np.asarray(args[10],dtype=int).reshape(-1).tolist())
        for i in range(len(x)):
            p=x.copy()
            p[i]+=1e-8 if p[i]<hi[i]-1e-8 else -1e-8
            _,pos=original_xyz(args,p)
            changed=np.any(pos.view(np.uint64)!=reference_z.view(np.uint64),axis=1)
            w+=int(changed.sum())
            ncoords+=len(pos)
        telemetry.append(dict(case_id=r["case_id"],stratum=r["stratum"],endpoint=endpoint,metrics=k,cocycle=len(x)-k,
            bounds_span_ratio=ratio(hi-lo),p6_gn_diagonal_max_min=gn_cond,p6_gn_diag_min=float(da.min()),p6_gn_diag_max=float(da.max()),
            p6_native_objective_gap=float(fg-f),native_objective=float(f),gradient_analytic_norm=float(np.linalg.norm(ag)),
            fd_step_A=h,fd_relative_disagreement=fd_drift,analytic_relative_error=err,
            paired_fd_crossing=max(results[0][1],results[1][1]),fd_projected_grad=pg(x,gb,lo,hi),
            changed_coordinate_fraction=w/ncoords,nonbonded_endpoint_fraction=len(involved)/args[7],nonbonded_pairs=len(args[10]),
            all_dense_pairs=args[7]**2,**features))
    return telemetry

def solve_arm(r,t,mode):
    args=args_array(t["args"])
    source=SLICES(relax_model="none")
    native=source.func
    opt=dict(t["opts"])
    x0=np.asarray(t["x0"])
    xref=np.asarray(t["output"]["x"])
    lb,ub=np.asarray(opt["bounds"],dtype=float).T
    args_scale=int(len(x0)-3*(args[7]-1))
    wall=perf_counter();cpu=process_time()
    started=perf_counter()
    g=GeometryObjective(args)
    p=OrderedTree(args[7],args[8],args[9])
    ref=symbolic=None
    if mode=="D01":source.get_coordinates=lambda a,n,*h:p.lift(a)
    use_analytic=mode in ("P6_joint","P6_diagonal","trust_constr_probe")
    scale=g.diagonal_scale(np.clip(x0,lb,ub)) if mode=="P6_diagonal" else np.ones_like(x0)
    if mode=="P6_diagonal":
        opt["bounds"]=list(zip(lb/scale,ub/scale,strict=True))
        opt["pgtol"]*=min(scale.min(),1/scale.max())
    counts=0
    elapsed=0.
    def value(y):
        nonlocal counts,elapsed
        t=perf_counter()
        counts+=1
        xv=y*scale
        if use_analytic:
            f,d=g.analytic(xv)
            ans=f,d*scale
        elif mode=="P6_vector": ans=g.vector(xv)
        else:ans=native(xv,*args)
        elapsed+=perf_counter()-t
        return ans
    s=perf_counter()
    if mode=="trust_constr_probe":
        # Diagnostic only. Native convergence and raw objective are evaluated independently afterward.
        res=minimize(value,np.clip(x0,lb,ub),jac=True,bounds=opt["bounds"],method="trust-constr",
                     options={"gtol":opt["pgtol"],"maxiter":min(120,opt["maxiter"])})
        yy=res.x;it=res.nit;task=str(res.message);warn=0 if res.success else 1
    else:
        opt["approx_grad"]=not use_analytic
        yy,_,info=fmin_l_bfgs_b(value,x0/scale,**opt)
        it=info["nit"];task=info["task"];warn=info["warnflag"]
    optim=perf_counter()-s
    total,pcpu=perf_counter()-wall,process_time()-cpu
    X=yy*scale
    original=SLICES(relax_model="none")
    actual=original.func(X,*args)
    expected=original.func(xref,*args)
    acceptance=dict(case_id=r["case_id"],stratum=r["stratum"],arm=mode,stage2_wall_s=total,cpu_s=pcpu,
      prepare_s=s-started,optimizer_s=optim,objective_s=elapsed,nit=it,f_or_fg_calls=counts,native_objective=float(actual),
      native_reference=float(expected),objective_rel_worsening=float((actual-expected)/max(abs(expected),1e-6)),
      task=str(task),warnflag=warn,p6_analytic_projected_inf=pg(X,g.analytic(X)[1],lb,ub),coordinate_scaled=(mode=="P6_diagonal"),
      native_same_physics_gate=actual<=expected+max(1e-6,.01*abs(expected)),stage2_only=True,
      exact_final_x=np.array_equal(X.view(np.uint64),xref.view(np.uint64)),native_relative_stopping_unchanged=(mode!="trust_constr_probe"),
      min_scale=float(scale.min()),max_scale=float(scale.max()))
    try:acceptance.update(compare_geom(geom(xref,args),geom(X,args)))
    except Exception as e:acceptance.update(symmetric_structure_match=False,geometry_error=repr(e))
    return acceptance
def worker(job):
    r,p,arm=job
    trace=load_trace(Path(p))
    try:return solve_arm(r,trace,arm)
    except Exception as err:return dict(case_id=r["case_id"],stratum=r["stratum"],arm=arm,error=repr(err),stage2_only=True)
def main():
    dev=json.loads((ROOT/"manifests/development.json").read_text())
    prof=[];num=[];archives=defaultdict(list)
    for r in dev:
        path=STAGE/"replays"/r["case_id"]/"cold"/"B0"
        row=json.loads((path/"receipt.json").read_text())
        opts=row.get("optimizer") or [{}]
        if not (path/"solver_trace.json.gz").is_file():
            prof.append(dict(case_id=r["case_id"],stratum=r["stratum"],status=row["status"],called=False))
            continue
        t=load_trace(path)
        c=t["task_counts"]
        y=dict(case_id=r["case_id"],stratum=r["stratum"],status=row["status"],called=True,**opts[-1],
               gradients_from_FG=sum(v for k,v in c.items() if k.startswith("(3,")),
               initial_fg=c.get("(3, 301)",0),line_search_fg=c.get("(3, 302)",0),
               line_search_accepted_steps=c.get("(1, 0)",0),
               line_search_fails=sum(v for k,v in c.items() if k.startswith("(8,")),
               reverse_comm_detail=json.dumps(c))
        prof.append(y)
        try:num.extend(inspect_case(r,t))
        except Exception as err:num.append(dict(case_id=r["case_id"],stratum=r["stratum"],numeric_error=repr(err)))
        archives[r["stratum"]].append((r,path))
    write("P340_LBFGSB_Profile.csv",prof)
    write("P340_Numerical_Condition.csv",num)
    selected=[]
    for s in ("fast","slow","failure"):
        chosen=archives[s]
        if chosen:selected+=[chosen[0],*([chosen[-1]] if len(chosen)>1 else [])]
    jobs=[(r,str(path),a) for r,path in selected for a in ARMS]
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(worker,jobs))
    write("P340_Solver_Comparison.csv",rows)
    write("P340_Geometry_Quality.csv",[r for r in rows])
    print("P340 cases",len(prof),"numeric",len(num),"solver rows",len(rows),flush=True)
if __name__=="__main__":main()
