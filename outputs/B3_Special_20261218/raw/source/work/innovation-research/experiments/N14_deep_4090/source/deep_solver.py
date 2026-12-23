"""Mixed exact and secant updates for the unchanged P96 residual problem."""
from dataclasses import dataclass, field
from time import perf_counter
import numpy as np
from scipy.linalg import solve

from stage2_residual import Stage2Residual

POLICIES=("full","secant","p2","p4","p8","p16","rho","A","B","C","D","E","F","G",
          "COMB01","COMB02","COMB03","COMB04","COMB05","learned")
FEATURES=("log_f","log_grad","log_delta","log_eta","log_gram_error","log_bond_error",
          "log_pair_error","rho","log_radius","age","log_active","toggled","rejected",
          "log_n","log_m","budget_fraction","log_expected_full_over_value")


@dataclass
class Frame:
    metric: np.ndarray
    arcs: np.ndarray
    value: np.ndarray
    signature: np.ndarray
    pair_active: np.ndarray
    q: np.ndarray
    pair_disp: np.ndarray
    pair_dist: np.ndarray


class DeepProblem(Stage2Residual):
    """Derivative kernel restricted by actual row and column selection."""

    def __init__(self, native, args):
        super().__init__(native,args)
        self.nfit=len(self.edge_i)
        self.ncovered=len(self.covered)
        self.nrep=len(self.pairs)
        self.total=self.nfit+self.ncovered+self.nrep
        self.stats={k:0 for group in ("value","full","rows","metric","native","linear","secant","control","multisecant")
                    for k in (f"{group}_n",f"{group}_s")}
        self.stats.update(derivative_elements=0,full_derivative_elements=0,partial_derivative_elements=0)
        self.coeff=self.inverse[:,len(self.cycle):]
        self.bond_indices=np.flatnonzero(self.bond)
        self.pair_coeff=None
        self.metric_masks=[]
        for k in range(self.metric_variables):
            membership=(self.groups==k).astype(float)
            self.metric_masks.append((membership[:,None]+membership[None,:])*.5)
        self.metric_masks=np.asarray(self.metric_masks)

    def charge(self,group,started):
        self.stats[group+"_n"]+=1
        self.stats[group+"_s"]+=perf_counter()-started

    def frame(self,x):
        tick=perf_counter()
        metric,cocycle=self.decoder.convert_params(x,self.ndim,self.order-1,self.lattice_type,self.standard)
        periodic=np.concatenate((self.cycle,cocycle)) if cocycle is not None else self.cycle
        arcs=self.inverse@periodic
        weighted=arcs[self.edge_i]@metric
        q=np.einsum("ij,ij->i",weighted,arcs[self.edge_j])
        terms=[self.fit_w*(q-self.target)]
        sig=np.zeros(self.total,dtype=np.uint8)
        if self.ncovered:
            qq=q[self.bond_indices]
            terms.append(self.covered_scale*(self.covered/np.sqrt(np.maximum(qq,1e-10)))**6)
            sig[self.nfit:self.nfit+self.ncovered]=(qq<=1e-10)
        active=np.empty(0,dtype=bool)
        disp=np.empty((0,3))
        dist=np.empty(0)
        if self.nrep:
            i,j=self.pairs.T
            cart=self.decoder.get_coordinates(arcs,self.nodes,self.shortest,self.spanning)@self.scaled_lattice
            disp=cart[i]-cart[j]
            exact=np.sqrt(np.sum(disp*disp,axis=1))
            dist=np.maximum(exact,1e-8)
            active=dist<self.pair_lj[:,0]
            sig[-self.nrep:]=2*active.astype(np.uint8)+(exact<=1e-8)
            rr=np.zeros(self.nrep)
            rr[active]=self.uncovered_scale*(self.pair_lj[active,1]/dist[active])**6
            terms.append(rr)
        res=Frame(metric,arcs,np.concatenate(terms),sig,active,q,disp,dist)
        self.charge("value",tick)
        return res

    def exact(self,x,frame,rows=None,columns="all"):
        tick=perf_counter()
        label="metric" if columns=="metric" else ("full" if rows is None else "rows")
        selected=np.arange(self.total) if rows is None else np.asarray(rows,dtype=np.intp)
        ncols=self.metric_variables if columns=="metric" else x.size
        result=np.zeros((len(selected),ncols),dtype=float)
        it=selected<self.nfit
        ib=(selected>=self.nfit)&(selected<self.nfit+self.ncovered)
        use=it|ib
        if use.any():
            basis=selected[use].copy()
            basis[basis>=self.nfit]=self.bond_indices[basis[basis>=self.nfit]-self.nfit]
            i,j=self.edge_i[basis],self.edge_j[basis]
            left,right=frame.arcs[i],frame.arcs[j]
            metric_delta=frame.metric[None,:,:]*self.metric_masks/x[:self.metric_variables,None,None]
            dgram=np.einsum("bi,kij,bj->bk",left,metric_delta,right,optimize=False)
            if columns=="all" and ncols>self.metric_variables:
                u=((self.coeff[i,:,None]*(right@frame.metric)[:,None,:])
                   +(self.coeff[j,:,None]*(left@frame.metric)[:,None,:]))
                dgram=np.concatenate((dgram,u.reshape(len(i),-1)),axis=1)
            factor=self.fit_w[basis].copy()
            if ib.any():
                covered=selected[ib]-self.nfit
                qq=frame.q[self.bond_indices[covered]]
                rc=frame.value[selected[ib]]
                factor[ib[use]]=np.where(qq<=1e-10,0.,-3*rc/np.maximum(qq,1e-10))
            result[use]=dgram*factor[:,None]
        ip=~use
        if columns=="all" and ip.any() and ncols>self.metric_variables:
            pair=selected[ip]-self.nfit-self.ncovered
            active=frame.signature[selected[ip]]==2
            if active.any():
                if self.pair_coeff is None:
                    coords=np.empty((self.nodes,self.coeff.shape[1]))
                    for c in range(coords.shape[1]):
                        axis=np.zeros_like(frame.arcs)
                        axis[:,0]=self.coeff[:,c]
                        coords[:,c]=self.decoder.get_coordinates(axis,self.nodes,self.shortest,self.spanning)[:,0]
                    i,j=self.pairs.T
                    self.pair_coeff=coords[i]-coords[j]
                k=pair[active]
                floor=frame.pair_dist[k]
                coeff=-6*frame.value[selected[ip][active]]/floor**2
                dot=frame.pair_disp[k]@self.scaled_lattice.T
                values=self.pair_coeff[k,:,None]*dot[:,None,:]*coeff[:,None,None]
                where=np.flatnonzero(ip)[active]
                result[where,self.metric_variables:]=values.reshape(len(k),-1)
        elements=len(selected)*ncols
        self.stats["derivative_elements"]+=elements
        self.stats["full_derivative_elements" if label=="full" else "partial_derivative_elements"]+=elements
        self.charge(label,tick)
        return result

    def original(self,x):
        tick=perf_counter()
        y=self.scalar(x)
        self.charge("native",tick)
        return y

    def block_eta(self,error,delta):
        eps=1e-12+1e-10*np.linalg.norm(delta)
        ends=(0,self.nfit,self.nfit+self.ncovered,self.total)
        return np.array([np.linalg.norm(error[i:j])/max(eps,np.linalg.norm(delta[i:j]))
                         for i,j in zip(ends,ends[1:])])

    def partitions(self):
        return (np.arange(self.nfit), np.arange(self.nfit,self.nfit+self.ncovered),
                np.arange(self.nfit+self.ncovered,self.total))


@dataclass
class State:
    x: np.ndarray
    frame: Frame
    jac: np.ndarray
    radius: float=.25
    age: int=0
    accepted: int=0
    rejected: int=0
    streak: int=0
    rank_age: int=0
    anchor: object=None
    history: tuple=field(default_factory=tuple)
    features: tuple=field(default_factory=tuple)


@dataclass
class Decision:
    state: State
    candidate: Frame
    xnew: np.ndarray
    step: np.ndarray
    error: np.ndarray
    delta: np.ndarray
    toggled: np.ndarray
    feature: np.ndarray
    block_eta: np.ndarray
    radius_next: float
    rho: float
    floor_gradient: float
    budget: int
    iteration: int


def next_radius(radius,rho,dnorm):
    if rho<.25:
        return radius*.4
    if rho>.75 and dnorm>.9*radius:
        return min(2*radius,2.)
    return radius


def as_features(p,s,new,delta,err,toggled,stats,eta,rho,radius,proj,remainder):
    prior=p.stats
    full=prior["full_s"]/max(1,prior["full_n"])
    value=prior["value_s"]/max(1,prior["value_n"])
    return np.array((np.log1p(new.value@new.value),np.log10(max(proj,1e-14)),np.log10(max(np.linalg.norm(delta),1e-14)),
          np.log1p(eta),*np.log1p(stats),np.clip(rho,-4.,4.),np.log10(max(radius,1e-12)),
          s.age,np.log1p(new.pair_active.sum()),len(toggled),s.streak,np.log1p(s.x.size),np.log1p(p.total),
          remainder/120.,np.log1p(full/max(1e-10,value))),dtype=np.float64)


def action(p,d,mode,policy=None):
    t=perf_counter()
    s=d.state
    eta=float(np.expm1(d.feature[3]))
    err_block=d.block_eta
    branch=len(d.toggled)>0
    age=s.age+1
    guard=not np.isfinite(d.feature).all() or np.linalg.norm(d.step)<1e-12
    if guard:
        res="full","invalid_or_small_step"
    elif mode=="full" or (mode in ("p2","p4","p8","p16") and age>=int(mode[1:])):
        res="full","scheduled"
    elif mode not in ("full","secant","p2","p4","p8","p16") and age>=16:
        res="full","maximum_age"
    elif mode=="rho" and d.rho<.25 and age>=2:
        res="full","poor_trust_prediction"
    elif mode in ("A","COMB02") and branch and (
        len(d.toggled)>=3 or np.linalg.norm(d.delta[d.toggled])>.12*max(1e-12,np.linalg.norm(d.delta))):
        res="full","branch_weight"
    elif mode in ("B","COMB01","COMB02","COMB03","COMB04") and age>=2 and (
        eta>.75 or (err_block[0]>.4 and err_block[0]>1.8*max(.05,eta))):
        res="full","scaled_block_secant"
    elif mode in ("C","COMB01","COMB02","COMB04") and age>=2 and (
        d.rho<.25 or (s.streak>0 and eta>.25) or (d.radius_next<.0125 and eta>.35)):
        res="full","joint_radius_rejection"
    elif mode=="D" and age>=max(2,min(16,int(2+np.expm1(d.feature[-1])))) and (eta>.15 or d.rho<.55):
        res="full","measured_work_amortization"
    elif mode in ("E","COMB03","COMB04") and (branch or max(err_block)>.35):
        res="partial","changed_or_unreliable_rows"
    elif mode in ("F","COMB05") and branch:
        res="full","discard_cross_branch_secants"
    elif mode in ("F","COMB05"):
        res="multi","limited_memory_secants"
    elif mode=="G":
        res="metric","exact_metric_columns"
    elif mode=="learned":
        if branch and (eta>.6 or d.rho<.25):
            res="full","safe_branch_fallback"
        elif not policy:
            res="full","missing_controller"
        else:
            allowed,selected=policy(np.asarray((*s.features[-7:],d.feature)))
            res=(selected,"predicted_action_cost") if allowed else action(p,d,"COMB01")
    else:
        res="reuse","acceptable_secant"
    p.charge("control",t)
    return res


def apply_decision(p,d,decision,mode):
    s=d.state
    if decision=="full":
        j=p.exact(d.xnew,d.candidate)
        age=0
        hist=()
        anchor=j
    else:
        tick=perf_counter()
        ss=d.step@d.step
        if ss<=1e-24:
            return apply_decision(p,d,"full",mode)
        j=s.jac+np.outer(d.error,d.step)/ss
        age=s.age+1
        hist=()
        anchor=s.anchor
        p.charge("secant",tick)
        if decision=="partial":
            diagnosed=[d.toggled]
            for val,rows in zip(d.block_eta,p.partitions()):
                if rows.size and val>.35:
                    # Pick up to the quarter of that block with largest weighted errors.
                    q=max(1,len(rows)//4)
                    diagnosed.append(rows[np.argsort(np.abs(d.error[rows]),kind="stable")[-q:]])
            subset=np.unique(np.concatenate(diagnosed))
            if len(subset)>.50*p.total:
                return apply_decision(p,d,"full",mode)
            if len(subset):
                j[subset]=p.exact(d.xnew,d.candidate,rows=subset)
        if decision=="metric":
            j[:,:p.metric_variables]=p.exact(d.xnew,d.candidate,columns="metric")
        if decision=="multi":
            tick=perf_counter()
            hist=(*s.history[-3:],(d.step,d.delta))
            S=np.column_stack([row[0] for row in hist])
            Y=np.column_stack([row[1] for row in hist])
            u,w,vt=np.linalg.svd(S,full_matrices=False)
            sel=w>max(1e-12,w[0]*1e-4)
            if sel.any():
                j=s.anchor+((Y-s.anchor@S)@vt[sel].T/w[sel])@u[:,sel].T
            p.charge("multisecant",tick)
            if mode=="COMB05":
                j[:,:p.metric_variables]=p.exact(d.xnew,d.candidate,columns="metric")
    return State(d.xnew,d.candidate,j,d.radius_next,age,s.accepted+1,s.rejected,0,age,
                 anchor,hist,(*s.features[-7:],d.feature))


def iterate(p,state,lo,hi,mode,limit,detail=False,policy=None,record=None):
    width=hi-lo
    if np.any(width<=0):
        raise ValueError("Requires positive box widths")
    seq=[]
    converged=False
    failures=0
    branches=0
    for k in range(limit):
        s=state
        r=s.frame.value
        z=s.jac*width
        g=z.T@r
        free=~(((s.x<=lo)&(g>0))|((s.x>=hi)&(g<0)))
        proj=float(np.max(np.abs(g[free]),initial=0.))
        if proj<1e-6:
            if s.age:
                j=p.exact(s.x,s.frame)
                state=State(s.x,s.frame,j,s.radius,0,s.accepted,s.rejected,s.streak,0,j,(),s.features)
                continue
            converged=True
            break
        t0=perf_counter()
        A=z[:,free].T@z[:,free]
        A.flat[::len(A)+1]+=max(1e-10,1e-7*np.max(A.diagonal()))
        d=np.zeros_like(s.x)
        d[free]=-solve(A,g[free],assume_a="pos")
        n=float(np.linalg.norm(d))
        if n>s.radius:
            d*=s.radius/n
        p.charge("linear",t0)
        clipped=np.clip(s.x+width*d,lo,hi)
        move=clipped-s.x
        estimate=r+s.jac@move
        predicted=float(r@r-estimate@estimate)
        checkout=p.frame(clipped)
        toggled=np.flatnonzero(checkout.signature!=s.frame.signature)
        branch=bool(toggled.size)
        branches+=int(branch)
        actual=float(r@r-checkout.value@checkout.value)
        if branch:
            actual=p.original(s.x)-p.original(clipped)
        eta=None
        rho=actual/predicted if predicted>max(0.,1e-20*max(1.,r@r)) else -np.inf
        bounded=next_radius(s.radius,rho,np.linalg.norm(move/width))
        accepted=bool(np.isfinite(rho) and rho>=.05 and actual>0.)
        why="reject_shrink"
        act="none"
        if accepted:
            dx=checkout.value-r
            err=dx-s.jac@move
            eta=float(np.linalg.norm(err)/max(1e-12,np.linalg.norm(dx)))
            errors=p.block_eta(err,dx)
            feat=as_features(p,s,checkout,dx,err,toggled,errors,eta,rho,bounded,proj,limit-k-1)
            decision=Decision(s,checkout,clipped,move,err,dx,toggled,feat,errors,bounded,rho,proj,limit-k-1,k)
            if record is not None:
                record(decision)
            act,why=action(p,decision,mode,policy)
            state=apply_decision(p,decision,act,mode)
        else:
            failures+=1
            refresh=s.age>0 and (mode not in ("C","COMB01","COMB02","COMB04","D","learned") or s.streak>=1 or branch or rho<-.5)
            jac=p.exact(s.x,s.frame) if refresh else s.jac
            if refresh:
                act,why="full","rejected_stale_model"
            state=State(s.x,s.frame,jac,bounded,0 if refresh else s.age,s.accepted,s.rejected+1,s.streak+1,
                        0 if refresh else s.rank_age,jac if refresh else s.anchor,() if refresh else s.history,s.features)
        if detail:
            err_after=None
            if branch:
                reference=p.exact(clipped,checkout,rows=toggled)
                # Detailed-only diagnostics; not included in light endpoint timing.
                err_after=float(np.linalg.norm(state.jac[toggled]-reference)/max(1e-12,np.linalg.norm(reference))) if accepted else None
            seq.append(dict(k=k,f=float(r@r),residual_norm=float(np.linalg.norm(r)),gradient=proj,
                variable_step=float(np.linalg.norm(move)),age_before=s.age,age_after=state.age,
                radius_before=s.radius,radius_after=state.radius,accepted=accepted,actual=actual,predicted=predicted,
                rho=rho if np.isfinite(rho) else None,eta=eta,active_pairs=int(s.frame.pair_active.sum()),
                branch_count=len(toggled),branch_rows=toggled.tolist(),branch_jac_relative_after=err_after,
                steps_left=limit-k-1,action=act,reason=why,cost=dict(p.stats)))
        if bounded<1e-10:
            # B3 fallback is owned by the official integration layer.
            break
    return state,dict(steps=k+1,success=converged,accepted=state.accepted,rejected=state.rejected,
                branch_changes=branches,projected_box_grad=proj,trace=seq)


def optimize(problem,x0,lo,hi,mode,limit=120,detail=False,policy=None,record=None):
    if mode not in POLICIES:
        raise ValueError(f"Unknown solver policy: {mode}")
    x=np.clip(x0,lo,hi)
    frame=problem.frame(x)
    j=problem.exact(x,frame)
    original=problem.original(x)
    if not np.isclose(frame.value@frame.value,original,rtol=1e-12,atol=1e-12):
        raise ValueError("Residual identity outside FP64 tolerance")
    state=State(x,frame,j,anchor=j)
    state,info=iterate(problem,state,lo,hi,mode,limit,detail,policy,record)
    f=problem.original(state.x)
    if not np.isclose(state.frame.value@state.frame.value,f,rtol=1e-12,atol=1e-12):
        raise ValueError("Terminal residual identity outside FP64 tolerance")
    return state.x,info
