"""Retain raw FP64 vectors for normwise comparison of the strong arithmetic baselines."""
import numpy as np
from scipy.optimize._numdiff import approx_derivative
from derivatives import GeometryDerivatives, exact_step_points
from p400_common import OUT,table
from study import digest,panel


def main():
    root=OUT/"P397_ordered_batch_fair_comparison"
    dst=OUT/"raw/gradient_vectors"
    dst.mkdir()
    results=[]
    for n,(r,t,c) in enumerate(list(panel())[:3]):
        lo,hi=np.asarray(c.opt["bounds"],dtype=np.float64).T
        x=np.clip(np.asarray(t["x0"],dtype=np.float64),lo,hi)
        ast=GeometryDerivatives(c)
        f0=ast.native(x)
        g0=approx_derivative(ast.native,x,f0=f0,method="2-point",abs_step=1e-8,bounds=(lo,hi))
        pts,dx=exact_step_points(x,lo,hi)
        _,ordered=ast.vector_forward(x,lo,hi)
        _,vector=ast.vector_forward(x,lo,hi,policy="numpy")
        reverse=np.divide(ast.batch(pts[::-1])[::-1]-f0,dx,out=np.zeros_like(dx),where=dx!=0)
        for name,g in (("NumPy",vector),("ordered",ordered),("reversed_rows",reverse)):
            norm=np.linalg.norm(g-g0)
            results.append(dict(case=n,source_case=r.get("case_id",r.get("case",n)),method=name,d=len(g),
                 grad_ref_sha=digest(g0),grad_sha=digest(g),bitwise=digest(g)==digest(g0),
                 absolute_linf=np.max(np.abs(g-g0)),relative_l2=norm/max(1e-15,np.linalg.norm(g0))))
        np.savez_compressed(dst/f"{n}.npz",p0=x,steps=dx,serial=g0,numpy=vector,ordered=ordered,reverse=reverse)
    table(root/"P397_Local_Gradient_Relative_Error.csv",results)
    print("Raw FP64 gradient controls",len(results),flush=True)

if __name__=="__main__":main()
