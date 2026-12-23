"""Use the archived P6 AD baseline and explicitly probe a witnessed LJ boundary."""
from time import perf_counter_ns
import numpy as np
import torch
from scipy.optimize._numdiff import approx_derivative
from slices.core import SLICES
from geometry import GeometryObjective,TorchGeometry
from common import R,D,B,A,PRE,states,args,error,out,rows
from profile344 import high_grad
from probes346 import comp,axis_bump
def main():
    torch.set_num_threads(1)
    lock={r["case_id"] for r in rows(R/"manifests/p346_panel.csv")}
    ac=[];ec=[]
    for r,t in states():
        if r["case_id"] not in lock:continue
        a=args(t);p=GeometryObjective(a)
        m=TorchGeometry(p,torch)
        lo,hi=np.asarray(t["opts"]["bounds"]).T
        s=SLICES(relax_model="none")
        f=lambda x:s.func(x,*a)
        ini=np.clip(t["x0"],lo,hi)
        end=np.array(t["output"]["x"])
        for name,x in (("initial",ini),("terminal",end)):
            ref=high_grad(p,x,lo,hi);native=f(x)
            for method in ("historical_P6_autodiff","historical_P6_mixed_AD"):
                tt=perf_counter_ns()
                val,g=m.evaluate(x,mixed=(method.endswith("mixed_AD")))
                ac.append(dict(case_id=r["case_id"],phase=name,arm=method,cpu_wall_ns=perf_counter_ns()-tt,objective_difference=val-native,**error(g,ref)))
        # At most one exact root per request. Keep missing states explicit.
        b0=comp(p,ini)[4];bv=comp(p,end)[4]-b0
        sols=[]
        for j,(zz,v,r0) in enumerate(zip(b0,bv,p.cut)):
            roots=np.roots(np.trim_zeros([v@v,2*zz@v,zz@zz-r0*r0],"f"))
            sols.extend((float(u.real),j) for u in roots if abs(u.imag)<1e-12 and 0<u.real<1)
        if not sols:
            ec.append(dict(case_id=r["case_id"],status="NO_SEGMENT_EVENT"))
            continue
        t0,j=min(sols);x=ini+t0*(end-ini)
        q=p.branch_signature(x)
        v=f(x);g=p.analytic(x)[1]
        sub=g.copy();idx=[]
        g0=approx_derivative(f,x,method="2-point",abs_step=1e-8,bounds=(lo,hi),f0=v)
        for i in range(len(x)):
            xp,h=axis_bump(x,i,lo,hi)
            if h and not np.array_equal(q,p.branch_signature(xp)):
                sub[i]=(f(xp)-v)/h
                idx.append(i)
        ec.append(dict(case_id=r["case_id"],status="ACTUAL_TAPE_SYNTHESIZED_BOUNDARY",alpha=t0,pair=j,
          corrected_axes=len(idx),old_abs_native_fd_error=np.max(np.abs(g-g0)),
          corrected_axis_max_error=np.max(np.abs(sub[idx]-g0[idx]),initial=0.),
          newer_abs_native_fd_error=np.max(np.abs(sub-g0))))
    out(D/"P346_P6_Autodiff_Control.csv",ac)
    out(D/"P346_N09_Boundary_Diagnostic.csv",ec)
    print("actual P6 CPU autograd",len(ac),"boundary cases",len(ec),flush=True)
if __name__=="__main__":main()
