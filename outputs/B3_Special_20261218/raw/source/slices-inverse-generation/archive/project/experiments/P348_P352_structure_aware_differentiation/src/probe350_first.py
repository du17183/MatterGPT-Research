"""Actual derivative probes on every taped context; P6, high precision and native controls."""
from time import perf_counter_ns,process_time_ns
from resource import getrusage,RUSAGE_SELF
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.optimize._numdiff import approx_derivative
from geometry import GeometryObjective,TorchGeometry
from derivatives import GeometryDerivatives,exact_step_points
from profile344 import high_grad
from study import C,B,R,H,jd,panel,out,error,bit,md,rows,args,Context

def try_point(p,y,h):
    a,ref,branch=y
    d=p.active_branch(a+h*ref)
    return np.array_equal(branch,d)
def point(r,t,c,which):
    import torch
    torch.set_num_threads(1)
    q=GeometryDerivatives(c)
    p6=q.p6_prepare()
    ad=TorchGeometry(p6,torch)
    lo,hi=np.asarray(t["opts"]["bounds"]).T
    x=(np.clip(t["x0"],lo,hi) if which=="initial" else np.array(t["output"]["x"]))
    reference=high_grad(p6,x,lo,hi)
    hcheck=high_grad(p6,x,lo,hi,scale=1.5e-6)
    orig=q.native(x)
    permitted=q.active_branch(x)
    tol_reference=error(reference,hcheck)
    pointdata=dict(case_id=r["case_id"],stratum=r["stratum"],phase=which,n=c.n,d=c.d,gram=len(c.i),uncovered=len(c.pairs),
                   cell_volume_A3=float(np.sqrt(np.linalg.det(c.inputs(x)[0]))),boundary_vars=int(np.sum((x==lo)|(x==hi))))
    steps,dx=exact_step_points(x,lo,hi)
    reference_stencil=np.array([q.native(y) for y in steps])
    baseline_g=approx_derivative(q.native,x,method="2-point",abs_step=1e-8,bounds=(lo,hi),f0=orig)
    root=np.random.default_rng(348352)
    dirref=[]
    for i in range(3):
        v=root.normal(size=len(x))
        v[(x-lo<1e-5)|(hi-x<1e-5)]=0
        if not np.linalg.norm(v):continue
        v/=np.linalg.norm(v)
        h=1e-6
        dirref.append((i,v,(q.native(x+h*v)-q.native(x-h*v))/(2*h),
            bool(np.array_equal(q.active_branch(x+h*v),permitted) and np.array_equal(q.active_branch(x-h*v),permitted))))
    def batch(policy):
        f0=q.native(x)
        y=q.batch(steps,policy)
        g=(y-f0)/dx
        return f0,g,dict(bitwise_probes=int(sum(np.float64(a).view(np.uint64)==np.float64(b).view(np.uint64) for a,b in zip(y,reference_stencil))),
            all_stencil_bitwise=bit(y,reference_stencil),max_abs_stencil=float(np.max(abs(y-reference_stencil))))
    def pure(mode):
        ff=lambda z:q.native(z,mode)
        f=ff(x)
        return f,approx_derivative(ff,x,method="2-point",abs_step=1e-8,bounds=(lo,hi),f0=f),{}
    def adaptive(mode):
        f,g=q.adaptive(x,lo,hi,mode)
        return f,g,{}
    def p6_joint():
        t=p6.analytic(x)
        return *t,{}
    def adh():
        t=ad.evaluate(x,mixed=False)
        return *t,{}
    modes={"native_B0":lambda:pure("B0"),"D01_forward":lambda:pure("D01"),
        "P6_full_analytic":p6_joint,
        "dense_analytic_Jt":lambda:(q.native(x),q.analytic(x),{}),
        "cpu_autodiff":adh,
        "numpy_batch":lambda:batch("numpy"),"compiled_order_batch":lambda:batch("ordered_c"),
        "hybrid_term_split":lambda:(q.native(x),q.hybrid(x,lo,hi),{}),
        "fixed":lambda:adaptive("fixed"),"relative":lambda:adaptive("relative"),
        "scaled":lambda:adaptive("scaled"),"central":lambda:adaptive("central")}
    data=[];components=[];direction=[]
    for arm,fn in modes.items():
        try:
            t0=perf_counter_ns();p0=process_time_ns();q.begin()
            v,g,status=fn()
            wall=perf_counter_ns()-t0;cpu=process_time_ns()-p0
            zz=error(g,reference)
            sign=np.asarray(g)
            data.append(dict(**pointdata,arm=arm,wall_ns=wall,cpu_ns=cpu,
                 rss_kib=getrusage(RUSAGE_SELF).ru_maxrss,base_gap=float(v-orig),base_bitwise=bit(v,orig),
                 gradient_bitwise_native=bit(g,baseline_g),ref_scale_disagreement=tol_reference["relative_l2"],
                 pass_grad=bool(zz["relative_l2"] is not None and zz["relative_l2"]<=2e-4 and (zz["cosine"] or 0)>=.999999),
                 **status,**zz,**q.tr))
            components.extend(dict(**pointdata,arm=arm,column=i,g=g[i],g_ref=reference[i],abs_delta=abs(g[i]-reference[i]),
                 bound=(x[i]==lo[i] or x[i]==hi[i])) for i in range(len(g)))
            for i,u,dr,stable in dirref:
                direction.append(dict(**pointdata,arm=arm,direction=i,stable=stable,fd_ref=dr,jvp=float(u@g),abs_delta=abs(dr-u@g)))
        except Exception as ex:
            data.append(dict(**pointdata,arm=arm,error=repr(ex)))
    j=q.jacobian(x);s=c.support()
    # Native residual numerical cross-check against the analytical matrix.
    jf=approx_derivative(c.residual,x,method="3-point",abs_step=1e-6,bounds=(lo,hi))
    verify=dict(**pointdata,r=jt_rows(j),d=c.d,max_outside=float(np.max(abs(j[~s]),initial=0)),
                jac_relative=float(np.linalg.norm(j-jf)/max(1e-30,np.linalg.norm(jf))),
                jac_max_abs=float(np.max(abs(j-jf))),
                active_clamps=int((~permitted).sum()),sparse_nnz=q.jacobian(x,need_sparse=True).nnz)
    return data,components,direction,verify
def jt_rows(j):return j.shape[0]
def main():
    a=[];b=[];u=[];v=[]
    for r,t,c in panel():
        for p in ("initial","terminal"):
            q,w,e,cc=point(r,t,c,p)
            a.extend(q);b.extend(w);u.extend(e);v.append(cc)
        print(r["case_id"],r["stratum"],[x.get("error") for x in a[-24:] if x.get("error")],flush=True)
    out(C/"P350_Gradient_Accuracy.csv",a)
    out(C/"P350_Gradient_Components.csv",b)
    out(C/"P350_Directional_Checks.csv",u)
    out(C/"P350_Analytic_Jacobian_Results.csv",v)
    for file,arms in [("P350_Autodiff_Results.csv",{"cpu_autodiff","P6_full_analytic"}),
        ("P350_Vectorized_FD_Results.csv",{"numpy_batch","compiled_order_batch","D01_forward"}),
        ("P350_Hybrid_Differentiation_Results.csv",{"hybrid_term_split","P6_full_analytic"}),
        ("P350_Adaptive_Step_Results.csv",{"fixed","relative","scaled","central"}),
        ("P350_Evaluation_Cost.csv",{q["arm"] for q in a})]:
        out(C/file,[r for r in a if r["arm"] in arms])
if __name__=="__main__":main()
