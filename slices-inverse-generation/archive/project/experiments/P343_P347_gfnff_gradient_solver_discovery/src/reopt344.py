"""Small real Stage2 re-optimizations with unchanged native box and stopping tolerances."""
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter,process_time
import numpy as np
from scipy.optimize import fmin_l_bfgs_b
from scipy.optimize._numdiff import approx_derivative
from slices.core import SLICES
from geometry import GeometryObjective
from algebra import OrderedTree
from common import B,states,args,out,error,bit
from numerics import geom,compare_geom
ARM=["B0_native","D01_native_forward","P6_joint","central_1e-6","scaled_forward"]
def run(z):
    r,t,arm=z
    a=args(t);x0=np.asarray(t["x0"],float);xr=np.asarray(t["output"]["x"],float)
    s=SLICES(relax_model="none");p=GeometryObjective(a);m=t["opts"];lo,hi=np.asarray(m["bounds"]).T
    if arm=="D01_native_forward":
        tree=OrderedTree(a[7],a[8],a[9])
        s.get_coordinates=lambda x,*others:tree.lift(x)
    cnt=[0,0]
    def f(x):
        cnt[0]+=1
        return s.func(x,*a)
    def fg(x):
        cnt[1]+=1
        if arm=="P6_joint":return p.analytic(x)
        v=f(x)
        if arm=="central_1e-6":g=approx_derivative(f,x,method="3-point",abs_step=1e-6,bounds=(lo,hi),f0=v)
        else:
            h=np.sqrt(np.finfo(float).eps)*np.maximum(1,np.abs(x))
            g=approx_derivative(f,x,method="2-point",abs_step=h,bounds=(lo,hi),f0=v)
        return v,g
    same=arm in ("B0_native","D01_native_forward")
    st=perf_counter();cpu=process_time()
    x,y,info=fmin_l_bfgs_b(f if same else fg,x0,**(m|{"approx_grad":same}))
    wall=perf_counter()-st;cpu=process_time()-cpu
    native=SLICES(relax_model="none").func(x,*a)
    raw_reference=t["output"]["f"]
    result=dict(case_id=r["case_id"],stratum=r["stratum"],arm=arm,stage2_only=True,wall_s=wall,cpu_s=cpu,
             called_scalar_f=cnt[0],called_joint=cnt[1],nfev=info["funcalls"],nit=info["nit"],task=info["task"],
             warning=info["warnflag"],native_f=native,reference_f=raw_reference,
             original_objective_gate=native<=raw_reference+max(1e-6,.01*abs(raw_reference)),exact_x=bit(x,xr))
    try:result.update(compare_geom(geom(xr,a),geom(x,a)))
    except Exception as e:result.update(symmetric_structure_match=False,geometry_error=repr(e))
    return result
def guarded(z):
    try:return run(z)
    except Exception as exc:return dict(case_id=z[0]["case_id"],stratum=z[0]["stratum"],arm=z[2],error=repr(exc))
def main():
    it=list(states())
    panel=[next(z for z in it if z[0]["stratum"]==k and len(z[1]["x0"])>=10) for k in ("fast","slow","failure")]
    jobs=[(r,t,a) for r,t in panel for a in ARM]
    with ProcessPoolExecutor(max_workers=5) as ex:output=list(ex.map(guarded,jobs))
    out(B/"P344_Reoptimization.csv",output)
    print(len(output),"frozen Stage2 solves",flush=True)
if __name__=="__main__":main()
