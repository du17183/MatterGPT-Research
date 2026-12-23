"""Twenty independently falsifiable tests on frozen P96 objective and solver states."""
from time import perf_counter_ns,process_time_ns
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from math import fsum
from pathlib import Path
from resource import RUSAGE_SELF,getrusage
import numpy as np
from scipy.optimize._numdiff import approx_derivative
from slices.core import SLICES
from geometry import GeometryObjective
from algebra import OrderedTree
from common import B,C,D,R,args,out,jd,rows,error,safe,bit,states
from profile344 import high_grad

def f2(f,x,lo,hi,h=1e-8):
    return approx_derivative(f,x,method="2-point",bounds=(lo,hi),abs_step=h,f0=f(x))
def central(f,x,lo,hi,h=1e-6):
    return approx_derivative(f,x,method="3-point",bounds=(lo,hi),abs_step=h,f0=f(x))
def comp(p,x,frozen=None):
    """Real P6-mode terms with separate optional fixed masks for complex execution."""
    x=np.asarray(x)
    diagvals=x[:p.k][p.groups];z=x[p.k:].reshape(-1,3)
    root=np.sqrt(diagvals)
    g=p.corr*root[:,None]*root[None,:]
    g[np.diag_indices(3)]=diagvals
    a=p.c+p.t@z
    q=np.sum((a@g)[p.i]*a[p.j],axis=1)
    d=(p.pc+p.pt@z)@p.scaled
    distance=np.sqrt(np.sum(d*d,axis=1))
    if frozen is None:
        cb=q[p.bond]>1e-10;floor=distance>1e-8;active=np.maximum(distance,1e-8)<p.cut
    else:cb,floor,active=frozen
    bden=np.where(cb,q[p.bond],1e-10)
    r=np.where(floor,distance,1e-8)
    residual=p.w*(q-p.target)**2
    bond=4*p.kb*(p.bsig/np.sqrt(bden))**12 if p.kb else np.zeros(len(bden),dtype=x.dtype)
    v=np.zeros_like(r);v[active]=4*p.ku*(p.sig[active]/r[active])**12
    return a,g,z,q,d,r,residual,bond,v,(cb,floor,active)

def axis_bump(x,j,lo,hi,s=1e-8):
    y=x.copy()
    step=min(s,hi[j]-x[j]) if hi[j]-x[j]>=s or hi[j]-x[j]>=x[j]-lo[j] else -min(s,x[j]-lo[j])
    y[j]+=step
    return y,y[j]-x[j]

def euler_eval(f,model,x,lo,hi):
    y=f(x)
    _,_,_,q,_,_,_,bond,_,(mask,_,_)=comp(model,x)
    radial=2*np.dot(model.w*q,q-model.target)-6*bond[mask].sum()
    largest=int(np.argmax(abs(x[:model.k])))
    g=np.zeros(len(x))
    probes=0
    for j in range(len(x)):
        if j==largest:continue
        xx,dx=axis_bump(x,j,lo,hi)
        if dx:g[j]=(f(xx)-y)/dx;probes+=1
    g[largest]=(radial-np.dot(g[:model.k],x[:model.k]))/x[largest]
    return y,g,probes

def term_gradient(p,x):
    a,g,z,q,d,r,residual,bond,v,(bondmask,floor,active)=comp(p,x)
    base=2*p.w*(q-p.target)
    if p.kb:
        z0=np.where(bondmask,-6*bond/np.maximum(q[p.bond],1e-10),0.)
        base[p.bond]+=z0
    diag=x[:p.k][p.groups]
    A=p.assign/diag[:,None]
    metric_jac=.5*g[...,None]*(A[:,None,:]+A[None,:,:])
    v1=np.einsum("ti,ijk,tj->tk",a[p.i],metric_jac,a[p.j])
    ag=a@g
    v2=p.t[p.i,:,None]*ag[p.j,None,:]+p.t[p.j,:,None]*ag[p.i,None,:]
    row=base[:,None]*np.column_stack((v1,v2.reshape(len(q),-1)))
    dm=np.zeros_like(d); usable=floor&active
    dm[usable]=(-12*v[usable]/r[usable]**2)[:,None]*(d[usable]@p.scaled.T)
    lj=p.pt[:,:,None]*dm[:,None,:]
    return np.concatenate((row,np.column_stack((np.zeros((len(lj),p.k)),lj.reshape(len(lj),p.nv-p.k)))))

class Panel:
    def __init__(self,r,t,phase):
        self.r,self.t,self.phase=r,t,phase
        self.a=args(t)
        self.s=SLICES(relax_model="none")
        self.model=GeometryObjective(self.a)
        self.lo,self.hi=np.asarray(t["opts"]["bounds"]).T
        self.original=np.clip(np.array(t["x0"]),self.lo,self.hi)
        self.terminal=np.array(t["output"]["x"])
        self.x=self.original if phase=="initial" else self.terminal
        self.native=lambda p:self.s.func(p,*self.a)
        self.f0=self.native(self.x)
        self.pf,self.pg=self.model.analytic(self.x)
        self.high=high_grad(self.model,self.x,self.lo,self.hi)
        self.fd=f2(self.native,self.x,self.lo,self.hi)
        self.central=central(self.native,self.x,self.lo,self.hi)
        self.path=[self.original]+[np.asarray(y) for y in t.get("iterates",[])]
        self.branch=self.model.branch_signature(self.x)
    def gerr(self,g,**kwargs):
        q=error(g,self.high)
        return dict(**q,passes=(q["relative_l2"] is not None and q["relative_l2"]<=2e-4 and (q["cosine"] or 0)>=.999999),**kwargs)
    def bound(self,y):
        return np.clip(y,self.lo,self.hi)
    def core(self):
        p,x,lo,hi=self.model,self.x,self.lo,self.hi
        t=self.t
        f=self.native;hist=self.path
        n=len(x)
        def case01():
            y,g,probes=euler_eval(f,p,x,lo,hi)
            return self.gerr(g,scalar_f=probes+1,saved_probes=n-probes,fx_equal=y==self.f0,
                 comparison="native/central/P6 tie, mathematical Euler")
        def case02():
            L=lambda q:np.concatenate(comp(p,q)[6:9])
            base=L(x);g=np.zeros(n)
            for j in range(n):
                y,h=axis_bump(x,j,lo,hi)
                if h:g[j]=fsum((L(y)-base).tolist())/h
            return self.gerr(g,scalar_f=0,loss_vector_calls=n+1,f_vector_gap=fsum(base)-self.f0,comparison="native F difference vs P6 termwise")
        def case03():
            if len(hist)<4:return dict(blocked="too few actual accepted points",passes=False)
            x0,x1,x2=hist[:3]
            y0=p.analytic(x0)[1];y1=p.analytic(x1)[1];y2=p.analytic(x2)[1]
            s=x1-x0
            yhat=y1+(y1-y0)*(np.dot(s,x2-x1)/max(np.dot(s,s),1e-30))
            er=error(yhat,y2)
            return dict(**er,passes=(er["relative_l2"] or 0)<=2e-4,
                        comparator_persistence_relative_l2=error(y1,y2)["relative_l2"],joint_f=3)
        def case04():
            e=np.abs(self.fd-self.high)+1e-12
            fixed=((x==lo)&(self.pg-e>0))|((x==hi)&(self.pg+e<0))
            ref=x-np.clip(x-self.high,lo,hi)
            g=self.pg.copy();g[fixed]=0
            alt=x-np.clip(x-g,lo,hi)
            return dict(screened=int(sum(fixed)),candidate_fraction=float(np.mean(fixed)),
                        wrong_screened=int(np.sum(ref[fixed]!=0)),passes=bool(np.all(ref[fixed]==0)),
                        max_abs_projected=float(np.max(abs(alt-ref))),interval_scope="empirical witness, already paid for reference")
        def case05():
            good=[]
            for k in range(3):
                rng=np.random.default_rng(343347+k)
                m=rng.choice([-1.,1.],size=(min(6,n),n))/np.sqrt(n)
                est=np.zeros(n)
                for y in m:
                    dx=self.bound(x+1e-6*y)-x
                    if np.linalg.norm(dx):est+=n*(f(x+dx)-self.f0)*dx/np.dot(dx,dx)/len(m)
                good.append(self.gerr(est))
            e=max((a["relative_l2"] or float("inf") for a in good))
            return dict(max_random_rel_l2=safe(e),passes=all(z["passes"] for z in good),scalar_f=3*min(6,n))
        def case06():
            hd=np.zeros(n);probes=0
            for j in range(n):
                w,h=axis_bump(x,j,lo,hi,1e-5)
                if h:hd[j]=abs(p.analytic(w)[1][j]-self.pg[j])/abs(h);probes+=1
            step=np.clip(np.sqrt(2*np.finfo(float).eps*max(abs(self.f0),1.)/np.maximum(hd,1e-10)),1e-9,1e-4)
            g=np.zeros(n);cross=0
            for j,h in enumerate(step):
                vv,hh=axis_bump(x,j,lo,hi,h)
                if not np.array_equal(p.branch_signature(vv),self.branch):
                    cross+=1;vv,hh=axis_bump(x,j,lo,hi)
                if hh:g[j]=(f(vv)-self.f0)/hh
            return self.gerr(g,scalar_f=n,joint_f=probes,branch_fallbacks=cross,h_min=step.min(),h_max=step.max())
        def case07():
            term=term_gradient(p,x)
            g=np.asarray([fsum(col.tolist()) for col in term.T])
            return self.gerr(g,error_P6=error(self.pg,self.high)["relative_l2"],sum_terms=len(term))
        def case08():
            frozen=comp(p,x)[9];g=[]
            for j in range(n):
                z=x.astype(complex)
                z[j]+=1e-25j
                rr=comp(p,z,frozen)
                g.append(np.imag(sum(np.sum(v) for v in rr[6:9]))/1e-25)
            return self.gerr(g,complex_calls=n,fixed_branch=True)
        def case09():
            g=self.pg.copy();changed=0
            for j in range(n):
                y,h=axis_bump(x,j,lo,hi)
                if h and not np.array_equal(self.branch,p.branch_signature(y)):
                    g[j]=(f(y)-self.f0)/h;changed+=1
            return self.gerr(g,corrected_axes=changed,scalar_f=changed,comes_from_P6=changed==0)
        def case10():
            e=np.abs(self.fd-self.high)+abs(self.central-self.high)
            low=np.abs(x-np.clip(x-(self.fd-e),lo,hi))
            high=np.abs(x-np.clip(x-(self.fd+e),lo,hi))
            cert=max(low.max(),high.max())<=1e-5
            reference=np.abs(x-np.clip(x-self.high,lo,hi)).max()<=1e-5
            return dict(upper_projected_inf=max(low.max(),high.max()),proposed_certificate=bool(cert),
                        ref_pass=bool(reference),false_stop=int(cert and not reference),
                        usable=int(cert),passes=not (cert and not reference),empirical_not_formal=True)
        def candidates():
            y=(self.terminal-self.original)
            if len(hist)>1 and np.linalg.norm(hist[1]-self.original):y=hist[1]-self.original
            if not np.linalg.norm(y):return []
            return [self.bound(x+a*y)-x for a in (0.5,1,2,4,-1)]
        def case11():
            if not candidates():return dict(blocked="zero actual accepted direction, no test",passes=False)
            saved=[];err=[];c=0
            for dx in candidates():
                point=x+dx
                rr=comp(p,point);L=np.concatenate(rr[6:9])
                base=self.f0+1e-4*np.dot(self.pg,dx)
                native=f(point);partial=np.cumsum(L)
                k=int(np.searchsorted(partial,base+1e-10,side="right"))
                flag=k<len(L);target=native>base
                if flag:c+=1
                err.append(flag and not target)
                saved.append(max(0,(len(L)-k-1)/max(len(L),1)))
            return dict(passes=not any(err),cert_rejects=c,false_rejects=sum(err),
                        avg_tail_share=float(np.mean(saved)),scalar_f=len(saved),
                        arithmetic_scope="upper bound for lazy terms; all constructed in this test")
        def case12():
            a=comp(p,self.original)[4];b=comp(p,self.terminal)[4]-a
            pred=[];invalid=0
            for aa,bb,r in zip(a,b,p.cut):
                c=np.array([np.dot(bb,bb),2*np.dot(aa,bb),np.dot(aa,aa)-r*r])
                if not np.any(c):continue
                roots=np.roots(np.trim_zeros(c,"f"))
                for z in roots:
                    if abs(z.imag)<1e-10 and 0<z.real<1:
                        tt=float(z.real);q=np.linalg.norm(aa+tt*bb)
                        pred.append(tt);invalid+=abs(q-r)>1e-8
            return dict(passes=invalid==0,lj_events=len(pred),invalid_roots=invalid,pairs=len(p.cut),
                        tested_segment="archived x0 to archived terminal; frozen L0")
        def case13():
            H=[]
            for j in range(n):
                y,h=axis_bump(x,j,lo,hi,1e-5)
                H.append((p.analytic(y)[1]-self.pg)/h if h else np.zeros(n))
            H=np.column_stack(H)
            H=(H+H.T)/2
            change=max(0.,1e-5-np.linalg.eigvalsh(H)[0])
            H=H+np.eye(n)*change
            k=p.k
            W=np.linalg.solve(H[k:,k:],H[k:,:k])
            b=np.linalg.solve(H[k:,k:],self.pg[k:])
            v=-np.linalg.solve(H[:k,:k]-H[:k,k:]@W,self.pg[:k]-H[:k,k:]@b)
            direction=np.r_[v,-b-W@v]
            full=-np.linalg.solve(H,self.pg)
            diag=-self.pg/np.maximum(np.diag(H),1e-5)
            def merit(q):
                y=self.bound(x+.001*q/max(np.linalg.norm(q,np.inf),1e-20))
                return f(y)-self.f0
            step,control=merit(direction),merit(diag)
            return dict(passes=step<=control+1e-10,post_F_change=step,diag_F_change=control,
                        step_rel_to_dense=error(direction,full)["relative_l2"],joint_f=n,matrix_d=n)
        def case14():
            if len(hist)<3:return dict(blocked="no same-request secants",passes=False)
            num=0;weak=0;rejected=0;false=0
            for a,b in zip(hist[:4],hist[1:5]):
                gh0=f2(f,a,lo,hi);gh1=f2(f,b,lo,hi);g0=p.analytic(a)[1];g1=p.analytic(b)[1]
                s=b-a
                observed=np.dot(s,gh1-gh0);analytic=np.dot(s,g1-g0)
                margin=np.dot(abs(s),abs(gh0-g0)+abs(gh1-g1))
                weak+=int(margin>=observed);rejected+=int(observed<=0)
                false+=int(observed>margin and analytic<=0);num+=1
            return dict(passes=false==0,curvature_uncertain=weak,original_nonpositive=rejected,false_sign_cert=false,secants=num)
        def case15():
            if len(hist)<3:return dict(blocked="need 2 real accepted steps",passes=False)
            a,b=hist[:2];s=b-a
            g1=p.analytic(a)[1];g2=p.analytic(b)[1]
            dy=np.dot(s,g2-g1)
            alpha=float(np.clip(-np.dot(s,g1)/max(dy,1e-30),0,3))
            actual=f(self.bound(a+alpha*s));control=f(b)
            return dict(passes=actual<=control+1e-10,alpha=alpha,proposal_f=actual,archived_step_f=control,scalar_f=2)
        def case16():
            base=self.f0;g=[];same=0
            for j in range(n):
                y,h=axis_bump(x,j,lo,hi)
                v=f(y)
                g.append((v-base)/h if h else 0.)
                same+=int(((v-base)+base)==v)
            stop_same=[]
            for a,b in zip(hist[:8],hist[1:9]):
                q=f(a);w=f(b)
                delta=(q-w)/max(abs(q),abs(w),1)
                modified=((q-base)-(w-base))/max(abs((q-base)+base),abs((w-base)+base),1)
                stop_same.append((delta<=1e7*np.finfo(float).eps)==(modified<=1e7*np.finfo(float).eps))
            return self.gerr(g,roundtrip=same,bad_stop=len(stop_same)-sum(stop_same),scalar_f=n+2*len(stop_same))
        def case17():
            can=candidates()
            if not can:return dict(blocked="no observed nonzero direction",passes=False)
            tline=t["task_counts"].get("(3, 302)",0)
            remaining=max(0,tline-t["output"]["info"]["nit"])
            denominator=t["output"]["info"]["funcalls"]
            pp=can[0]
            norm=np.linalg.norm(pp)
            if not norm:return dict(blocked="bound-clipped direction zero",passes=False)
            yy=pp/norm
            h=1e-7
            point=self.bound(x+h*yy);dx=point-x
            forward=(f(point)-self.f0)
            direct=np.dot(self.pg,dx)
            tol=max(1e-20,np.linalg.norm(dx))
            return dict(passes=abs(forward-direct)/tol<=1e-4,
                        directional_abs=abs(forward-direct)/tol,FG_line=tline,FG_max_deferred=remaining,
                        nominal_F_upper_saved=remaining*n/max(denominator,1),scalar_f=1)
        def case18():
            support=np.zeros((len(p.i)+len(p.pt),n),dtype=bool)
            support[:len(p.i),:p.k]=True  # conservative all metric representation directions
            support[:len(p.i),p.k:]=np.repeat((p.t[p.i]!=0)|(p.t[p.j]!=0),3,axis=1)
            support[len(p.i):,p.k:]=np.repeat(p.pt!=0,3,axis=1)
            collide=(support.astype(np.int32).T@support.astype(np.int32))!=0
            np.fill_diagonal(collide,False)
            colors=[]
            assignments=[]
            for j in range(n):
                for k,u in enumerate(colors):
                    if not collide[j,u].any():u.append(j);assignments.append(k);break
                else:colors.append([j]);assignments.append(len(colors)-1)
            return dict(passes=len(colors)<=.7*n,support_density=float(support.mean()),conflict_density=float(collide.mean()),
                        colors=len(colors),dimensions=n,computed_candidate_eval=False,structural_bound_scope="P6 residual assembly blocks")
        def case19():
            scale=p.diagonal_scale(x)
            s=2.**np.rint(np.log2(scale))
            g=np.zeros(n);exact=0
            for j in range(n):
                pt,delta=axis_bump(x,j,lo,hi)
                q=pt/s
                xx=q*s
                exact+=int(bit(xx,pt))
                if delta:g[j]=(f(xx)-self.f0)/(xx[j]-x[j])
            return self.gerr(g,dyadic_cases=exact,scale_min=s.min(),scale_max=s.max(),
                        scalar_f=n,baseline="original variable and P6 GN scale")
        def case20():
            if n-p.k<2:return dict(blocked="cocycle block too small",passes=False)
            i=p.k;j=i+1
            xl=x.copy();xl[i]=lo[i]+lo[j];xl[j]=hi[j]
            inverse=xl.copy();inverse[i]=xl[i]-xl[j]
            skew_ok=bool((inverse[i]>=lo[i]) and (inverse[i]<=hi[i]))
            return dict(passes=skew_ok,
                        unsafe_axis_box_witness=float(max(0,lo[i]-inverse[i],inverse[i]-hi[i])),
                        determinant=1,native_band_low=float(lo[i]),native_band_high=float(hi[i]),
                        reason="axis bound image of shear has a linear slab")
        return [case01,case02,case03,case04,case05,case06,case07,case08,case09,case10,case11,case12,
                case13,case14,case15,case16,case17,case18,case19,case20]

def run(record):
    r,t,phase=record
    ctx=Panel(r,t,phase)
    result=[]
    own=dict(case_id=r["case_id"],stratum=r["stratum"],point=phase,n=ctx.a[7],variables=len(ctx.x))
    baselines=[]
    for mode in ("native","D01","P6_joint","central"):
        if mode=="native":
            call=lambda:f2(ctx.native,ctx.x,ctx.lo,ctx.hi)
        elif mode=="D01":
            tree=OrderedTree(ctx.a[7],ctx.a[8],ctx.a[9]);d=SLICES(relax_model="none")
            d.get_coordinates=lambda aa,*z:tree.lift(aa)
            call=lambda:f2(lambda y:d.func(y,*ctx.a),ctx.x,ctx.lo,ctx.hi)
        elif mode=="P6_joint":call=lambda:ctx.model.analytic(ctx.x)[1]
        else:call=lambda:central(ctx.native,ctx.x,ctx.lo,ctx.hi)
        w=perf_counter_ns();g=call()
        baselines.append(dict(**own,arm=mode,wall_ns=perf_counter_ns()-w,**ctx.gerr(g)))
    for i,algo in enumerate(ctx.core(),1):
        start,cpu=perf_counter_ns(),process_time_ns()
        try:data=algo()
        except Exception as e:data=dict(passes=False,runtime_error=repr(e))
        data=dict(data,wall_ns=perf_counter_ns()-start,cpu_ns=process_time_ns()-cpu,peak_kib=getrusage(RUSAGE_SELF).ru_maxrss)
        result.append(dict(id=f"N{i:02d}",**own,**data))
    return result,baselines
def main():
    work=list(states())
    real=[]
    for k in ("fast","slow","failure"):
        e=[p for p in work if p[0]["stratum"]==k]
        real+=[e[0],e[-1]]
    out(R/"manifests/p346_panel.csv",[dict(case_id=r["case_id"],request=r["request"],input_sha=r["input_sha"],stratum=r["stratum"]) for r,_ in real])
    with ProcessPoolExecutor(max_workers=6) as pool:
        results=list(pool.map(run,[(r,t,s) for r,t in real for s in ("initial","terminal")]))
    focal=[r for a,b in results for r in a]
    ref=[r for a,b in results for r in b]
    out(D/"P346_Raw_Numerical_Checks.csv",focal)
    out(D/"P346_Common_Baselines.csv",ref)
    print("Direction state checks",Counter(r["id"] for r in focal),"errors",[(r["id"],r["case_id"],r.get("runtime_error")) for r in focal if r.get("runtime_error")],flush=True)
if __name__=="__main__":main()
