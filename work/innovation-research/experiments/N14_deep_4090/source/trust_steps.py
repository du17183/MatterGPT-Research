"""Projected trust steps, including residual secants and Schur ablations."""
import numpy as np
from scipy.linalg import solve


def schur_step(a, g, split, coupling=True):
    x = a[:split,:split]
    y = a[split:,split:]
    z = a[:split,split:]
    inv_y_g = solve(y,g[split:],assume_a="pos")
    if not coupling:
        return -np.r_[solve(x,g[:split],assume_a="pos"),inv_y_g]
    inv_y_z = solve(y,z.T,assume_a="pos")
    s1 = solve(x-z@inv_y_z,g[:split]-z@inv_y_g,assume_a="pos")
    return -np.r_[s1,inv_y_g-inv_y_z@s1]


def bounded_steps(problem, x0, lo, hi, mode, limit=120):
    """Radius in unit-box coordinates; report all rejected steps and refreshes."""
    width = hi-lo
    x=np.clip(x0,lo,hi)
    if np.any(width<=0.):
        raise ValueError("Active study requires positive box widths")
    r, signature, _, j = problem.terms(x,derivatives=True)
    radius=0.25
    accepts=rejects=branch_changes=refreshes=0
    solved=False
    refreshed=True
    records=[]
    for iteration in range(limit):
        js=j*width
        g=js.T@r
        excluded=((x<=lo)&(g>0)) | ((x>=hi)&(g<0))
        free=~excluded
        projected=float(np.max(np.abs(g[free]),initial=0.))
        if projected<1e-6:
            if not refreshed:
                _, _, _, j=problem.terms(x,derivatives=True)
                refreshes+=1
                refreshed=True
                continue
            solved=True
            break
        a=js[:,free].T@js[:,free]
        a.flat[::len(a)+1]+=max(1e-10,1e-7*np.max(a.diagonal()))
        d=np.zeros_like(x)
        nmetric=int(free[:problem.metric_variables].sum())
        if mode in ("schur","uncoupled") and 0<nmetric<len(a):
            d[free]=schur_step(a,g[free],nmetric,mode=="schur")
        else:
            d[free]=-solve(a,g[free],assume_a="pos")
        norm=np.linalg.norm(d)
        if norm>radius:
            d*=radius/norm
        xnew=np.clip(x+width*d,lo,hi)
        s=xnew-x
        d=s/width
        projected_r=r+j@s
        predicted=float(r@r-projected_r@projected_r)
        trial, newsig, _, _=problem.terms(xnew)
        changed=signature!=newsig
        branch_changes+=int(changed)
        actual=float(r@r-trial@trial)
        if changed and mode!="periodic":
            actual=problem.scalar(x)-problem.scalar(xnew)
        ratio=actual/predicted if predicted>0 else -np.inf
        accept=bool(np.isfinite(ratio) and ratio>=0.05 and actual>0)
        if accept:
            accepts+=1
            error=float(np.linalg.norm(trial-projected_r)/max(1e-12,np.linalg.norm(trial-r)))
            renew = mode not in ("broyden","periodic") or accepts%8==0
            if mode=="broyden":
                renew |= changed or error>0.6
            if renew:
                _,_,_,j=problem.terms(xnew,derivatives=True)
                refreshes+=1
                refreshed=True
            else:
                j=j+np.outer(trial-projected_r,s)/(s@s)
                refreshed=False
            x,r,signature=xnew,trial,newsig
        else:
            rejects+=1
            if not refreshed:
                _,_,_,j=problem.terms(x,derivatives=True)
                refreshes+=1
                refreshed=True
        if ratio<0.25 or (changed and mode!="periodic"):
            radius*=0.4
        elif ratio>0.75 and np.linalg.norm(d)>0.9*radius:
            radius=min(2*radius,2.)
        records.append(dict(accepted=accept,branch_changed=changed,ratio=ratio if np.isfinite(ratio) else None,
                            radius=radius,objective=float(r@r),jac_rebuilt=refreshed))
        if radius<1e-10:
            break
    return x,dict(steps=iteration+1,success=solved,accepted=accepts,rejected=rejects,
                  branch_changes=branch_changes,jac_refreshes=refreshes,projected_box_grad=projected,trace=records)
