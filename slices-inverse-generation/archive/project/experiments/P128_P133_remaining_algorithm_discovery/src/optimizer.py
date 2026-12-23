"""Native Stage2 branches, learned updates, and independent solver comparisons."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import argparse
import math
from time import perf_counter

import numpy as np
from scipy.optimize import fmin_l_bfgs_b
import torch
from torch import nn

from common import HOME, SEED, dump, journal, append, receipt, write_csv
from geometry import GeometryObjective, TorchGeometry
from evaluate125 import endpoint


class Objective(TorchGeometry):
    def __call__(self,x):
        t,m=self.torch,self.m
        z=x[m.k:].reshape(-1,3)
        d=x[:m.k][self.groups]
        s=d.sqrt()
        g=(self.corr*s[:,None])*s[None,:]
        g=g-t.diag(g.diagonal())+t.diag(d)
        a=self.c+self.t@z
        q=((a@g)[self.i]*a[self.j]).sum(-1)
        val=(self.w*(q-self.target).square()).sum()+self.repulsion(z)
        if m.kb:
            v=q[self.bond].clamp_min(1e-10).sqrt()
            val=val+(4*m.kb*(self.bsig/v)**12).sum()
        return val

    def residuals(self,x):
        t,m=self.torch,self.m
        z=x[m.k:].reshape(-1,3)
        d=x[:m.k][self.groups]
        s=d.sqrt()
        g=(self.corr*s[:,None])*s[None,:]
        g=g-t.diag(g.diagonal())+t.diag(d)
        a=self.c+self.t@z
        q=((a@g)[self.i]*a[self.j]).sum(-1)
        dist=((self.pc+self.pt@z)@self.scaled).square().sum(1).clamp_min(1e-16).sqrt()
        rep= t.where(dist<self.cut,math.sqrt(4*m.ku)*(self.sig/dist)**6,0.)
        bond=(math.sqrt(4*m.kb)*(self.bsig/q[self.bond].clamp_min(1e-10).sqrt())**6) if m.kb else q[:0]
        return t.cat((self.w.sqrt()*(q-self.target),rep,bond))


def arguments(row):
    return tuple(np.asarray(value) if i in {2,5,6,15,20} else value for i,value in enumerate(row["kwargs"]["args"]))


def case(row):
    obj=GeometryObjective(arguments(row))
    lim=np.asarray(row["kwargs"]["bounds"],float)
    x=np.clip(np.asarray(row["x"],float),lim[:,0],lim[:,1])
    return obj, x, lim


def tensor(x):
    return torch.tensor(x,dtype=torch.float64)


def proj(x,l):
    return torch.minimum(torch.maximum(x,l[:,0]),l[:,1])


def pstep(g,l):
    space=l[:,1]-l[:,0]
    grad=g*space
    return .12*space*grad/grad.abs().amax().clamp_min(1e-6)


class Update(nn.Module):
    def __init__(self):
        super().__init__()
        self.net=nn.Sequential(nn.Linear(4,24),nn.Tanh(),nn.Linear(24,1)).double()
        nn.init.zeros_(self.net[-1].weight)
        nn.init.zeros_(self.net[-1].bias)

    def forward(self,x,g,l,k,kind):
        w=(l[:,1]-l[:,0]).clamp_min(1e-8)
        z=(x-l[:,0])/w
        r=g*w
        a=r/r.abs().amax().clamp_min(1e-5)
        chart=(torch.arange(len(x))<k).double()
        phi=torch.stack((z-.5,a,(r.abs().log1p()/12).clamp_max(2),chart),-1)
        h=self.net(phi).squeeze(-1)
        if kind=="init":
            return proj(x+.18*w*h.tanh(),l)
        return proj(x-pstep(g,l)*(2*h.sigmoid()),l)


class Timeout(Exception):
    pass


def fit_update(tag,mode,train,val,path,steps):
    torch.manual_seed(SEED)
    rng=np.random.default_rng(SEED)
    p=Update()
    opt=torch.optim.AdamW(p.parameters(),lr=.003,weight_decay=.01)
    train_data=[case(r) for r in train]
    validation=[case(r) for r in val]
    weights=path/(mode+".pt")
    stats=[]
    start=perf_counter()
    best=np.inf
    calls=0
    for step in range(1,steps+1):
        k=int(rng.integers(len(train_data)))
        m,x,lim=train_data[k]
        gx=m.analytic(x)[1]
        ts,tl,tg=map(tensor,(x,lim,gx))
        ob=Objective(m,torch)
        y=p(ts,tg,tl,m.k,"learn" if tag=="I18" else "init")
        calls+=2
        if mode=="Unroll":
            for _ in range(3):
                g=torch.autograd.grad(ob(y),y,create_graph=True)[0]
                y=proj(y-.2*pstep(g,tl),tl)
                calls+=1
        loss=ob(y).clamp_min(0).log1p()
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(p.parameters(),.5)
        opt.step()
        if step in (250,600,1200,steps):
            with torch.no_grad():
                e=[]
                for q,s,l in validation:
                    f,g=q.analytic(s)
                    z=p(tensor(s),tensor(g),tensor(l),q.k,"learn" if tag=="I18" else "init").numpy()
                    if mode=="Unroll":
                        for j in range(3):
                            gradient=q.analytic(z)[1]
                            z=proj(tensor(z)-.2*pstep(tensor(gradient),tensor(l)),tensor(l)).numpy()
                    e.append(np.log1p(q.vector(z))-np.log1p(f))
            stats.append(dict(arm=mode,steps=step,train_objective_calls=calls,
                              validation_log_change=float(np.mean(e)),wall_s=perf_counter()-start))
            if np.mean(e)<best:
                best=np.mean(e)
                torch.save(p.state_dict(),weights)
    return stats


def init_solver_worker():
    from slices.core import SLICES
    global native_objective
    native_objective=SLICES(graph_method="econnn",relax_model="none").func
    torch.set_num_threads(1)


def eval_case(task):
    row,b,spec,path=task
    if spec in ("Stage1","Stage2Ref"):
        f,h=("F0","H0") if spec=="Stage1" else ("F1","H1")
        u=endpoint((b,dict(id=row["id"],arm=spec,F=b[f],H=b[h])))
        return u | dict(objective=None,initial_objective=None,solver_calls=0,
                        rejection_trials=0,steps=0,stop="FROZEN_NATIVE",
                        solver_s=None,setup_s=row["native_setup_s"],
                        stage12_s=b["stage1_s"] if spec=="Stage1" else b["stage12_s"],
                        projected_gradient_inf=None,physical_calls=0)
    m,x,lim=case(row)
    typ=spec
    native_args=arguments(row) if spec=="NativeFD" else None
    start=perf_counter()
    calls=0
    rejects=0
    max_calls=120 if spec!="NativeFD" else 120*(len(x)+1)
    initial=m.vector(x)
    iterations=0
    reason="DONE"
    stored=(initial,x.copy())

    def func(w):
        nonlocal calls,stored
        if calls>=max_calls or perf_counter()-start>3.:
            raise Timeout()
        calls+=1
        f,g=m.analytic(w)
        if f<stored[0]:
            stored=(f,w.copy())
        return f,g

    def finite_difference_objective(w):
        nonlocal calls,stored
        if calls>=max_calls or perf_counter()-start>3.:
            raise Timeout()
        calls+=1
        f=float(native_objective(w,*native_args))
        if f<stored[0]:
            stored=(f,w.copy())
        return f

    p=None
    if spec in ("Learning","Monotone","Init","InitFixed","Unroll"):
        p=Update()
        filename="Learning" if spec in ("Learning","Monotone") else "Init" if spec in ("Init","InitFixed") else "Unroll"
        p.load_state_dict(torch.load(path/(filename+".pt"),weights_only=True,map_location="cpu"))
    try:
        if spec in ("NativeFD","P6Analytic"):
            ff=finite_difference_objective if spec=="NativeFD" else func
            x,_,r=fmin_l_bfgs_b(ff,x,bounds=list(map(tuple,lim)),approx_grad=spec=="NativeFD",pgtol=1e-5,
                               m=10,factr=1e7,epsilon=1e-8,maxfun=max_calls,maxiter=120,maxls=20)
            iterations=r["nit"]
            reason=str(r["task"])
        elif spec in ("FixedGD","Learning","Monotone"):
            for _ in range(60):
                f,g=func(x)
                pg=g.copy()
                pg[(x<=lim[:,0]+1e-10)&(g>0)]=0
                pg[(x>=lim[:,1]-1e-10)&(g<0)]=0
                if np.max(np.abs(pg))<=1e-5:
                    reason="PROJECTED_GRAD"
                    break
                if spec=="FixedGD":
                    xp=proj(tensor(x)-.15*pstep(tensor(pg),tensor(lim)),tensor(lim)).numpy()
                else:
                    with torch.inference_mode():
                        xp=p(tensor(x),tensor(pg),tensor(lim),m.k,"learn").numpy()
                if spec=="Monotone":
                    fp,_=func(xp)
                    if fp>f:
                        rejects+=1
                        # Charged to the same objective budget, including analytic fallback.
                        adjusted=False
                        for k in range(1,5):
                            y=x+(xp-x)/(2**k)
                            if func(y)[0]<=f:
                                xp=y
                                adjusted=True
                                break
                            rejects+=1
                        if not adjusted:
                            xp=proj(tensor(x)-.005*pstep(tensor(pg),tensor(lim)),tensor(lim)).numpy()
                            if func(xp)[0]>f:
                                reason="NO_DESCENT"
                                break
                x=xp
                iterations+=1
        else:
            f,g=func(x)
            with torch.inference_mode():
                x=p(tensor(x),tensor(g),tensor(lim),m.k,"init").numpy()
            v=3 if spec in ("Unroll","InitFixed") else 0
            for _ in range(v):
                _,g=func(x)
                x=proj(tensor(x)-.2*pstep(tensor(g),tensor(lim)),tensor(lim)).numpy()
                iterations+=1
    except Timeout:
        x=stored[1]
        reason="BUDGET_EXHAUSTED_BEST_SEEN"
    stop=perf_counter()-start
    d,z,h=m.unpack(x)
    a=m.c+m.t@z
    pred=dict(id=row["id"],F=(m.s@a).tolist(),H=np.linalg.cholesky(h).tolist(),arm=typ)
    metric=endpoint((b,pred))
    actual=m.vector(x)
    projected=m.analytic(x)[1]
    projected[(x<=lim[:,0]+1e-10)&(projected>0)]=0
    projected[(x>=lim[:,1]-1e-10)&(projected<0)]=0
    return metric | dict(objective=actual,initial_objective=initial,solver_calls=calls,reported_metric_calls_excluded=3,
                         rejection_trials=rejects,steps=iterations,stop=reason,solver_s=stop,setup_s=row["native_setup_s"],
                         stage12_s=row["native_setup_s"]+stop,projected_gradient_inf=float(np.max(np.abs(projected))),
                         physical_calls=0)


def evaluate(path,test,by,arms,tag):
    with ProcessPoolExecutor(max_workers=8,initializer=init_solver_worker) as p:
        all_=list(p.map(eval_case,((r,by[r["id"]],a,path) for r in test for a in arms),chunksize=3))
    with (path/"per_case.jsonl").open("x") as f:
        for x in all_:append(f,x)
    grouped={a:[r for r in all_ if r["arm"]==a] for a in arms}
    import fit
    summary={}
    for arm,rows in grouped.items():
        u=fit.panel_stats(rows)
        for f in ("objective","solver_calls","stage12_s","solver_s","projected_gradient_inf"):
            items=[r[f] for r in rows if r.get(f) is not None]
            u[f]=float(np.mean(items)) if items else None
        u["stops"]=dict(Counter(r["stop"] for r in rows))
        summary[arm]=u
    base="P6Analytic" if tag=="I18" else "InitFixed"
    candidate="Monotone" if tag=="I18" else "Unroll"
    if tag=="I18":
        q=fit.comparisons(grouped[candidate],grouped[base])
        s1={r["id"]:r for r in grouped[base]}
        dif=[(r["objective"]-s1[r["id"]]["objective"])/max(1,s1[r["id"]]["objective"]) for r in grouped[candidate]]
        acceptable=sum(x<=.01 for x in dif)
        speed=1-summary[candidate]["stage12_s"]/summary[base]["stage12_s"]
        gate=acceptable/len(test)>=.95 and speed>=.10 and q["fractional_rms"]["relative"]>=-.05 and q["match"]["delta"]>=-.03 and q["legality"]["delta"]>=-.03
        t0=np.array([r["stage12_s"] for r in grouped[candidate]])
        t1=np.array([s1[r["id"]]["stage12_s"] for r in grouped[candidate]])
        ix=np.random.default_rng(12803).integers(len(test),size=(4000,len(test)))
        ci=np.quantile(1-t0[ix].sum(1)/t1[ix].sum(1),[.025,.975]).tolist()
        result=dict(speed_gain=speed,speed_gain_CI=ci,passing_same_objective=acceptable,independent=q)
    else:
        q=fit.comparisons(grouped[candidate],grouped[base])
        gate=fit.pass_quality(q)
        result=dict(independent=q,against_plain=fit.comparisons(grouped[candidate],grouped["Init"]),
                    against_stage1=fit.comparisons(grouped[candidate],grouped["Stage1"]),
                    against_stage2=fit.comparisons(grouped[candidate],grouped["Stage2Ref"]))
    return result | dict(direction=tag,status="CONDITIONAL GO" if gate else "STOP",gate1=bool(gate),gate2=False,
                         fold_n=len(test),summary=summary,gpu_h=0)


def derivative_checks(cals,out):
    gradients=[]
    for r in cals[:16]:
        m,x,lim=case(r)
        obj=Objective(m,torch)
        x=.99*x+.01*lim.mean(1)
        t=tensor(x).requires_grad_()
        v=tensor(np.linspace(-1,1,len(x)))
        v=v/v.norm()
        h=1e-5
        branch=np.array_equal(m.branch_signature(x+h*v.numpy()),m.branch_signature(x-h*v.numpy()))
        f=m.analytic(x)
        value=obj(t)
        grad=torch.autograd.grad(value,t,create_graph=True)[0]
        auto=torch.autograd.grad((grad*v).sum(),t)[0].detach().numpy()
        dx=h*v.numpy()
        fd=(m.analytic(x+dx)[1]-m.analytic(x-dx)[1])/(2*h)
        err=float(np.linalg.norm(auto-fd)/max(1,np.linalg.norm(fd)))
        grad_err=float(np.linalg.norm(grad.detach().numpy()-f[1])/max(1,np.linalg.norm(f[1])))
        stationary_x,_,_=fmin_l_bfgs_b(m.analytic,x,bounds=list(map(tuple,lim)),maxfun=120,maxiter=120,
                                        pgtol=1e-7,factr=1e5)
        localH=torch.autograd.functional.hessian(obj,tensor(stationary_x)).numpy()
        eig=float(np.linalg.eigvalsh(localH).min())
        interior=bool(np.min(np.minimum(stationary_x-lim[:,0],lim[:,1]-stationary_x))>1e-5)
        stationary=float(np.linalg.norm(m.analytic(stationary_x)[1],ord=np.inf))<1e-5
        okay=branch and err<=1e-4 and grad_err<=1e-7 and abs(float(value.detach())-f[0])<=1e-8*max(f[0],1)
        gradients.append(dict(id=r["id"],branch=bool(branch),hvp_error=err,grad_error=grad_err,minimum_Hessian_eigenvalue=eig,
                              interior=interior,stationary=stationary,fd_pass=bool(okay),
                              implicit_certificate=bool(okay and eig>1e-8 and interior and stationary)))
    write_csv(out/"derivative_checks.csv",gradients)
    return dict(n=len(gradients),passing=sum(r["fd_pass"] for r in gradients),
                implicit_eligible=sum(r["implicit_certificate"] for r in gradients),
                implicit_state="NOT_RUN_WITHOUT_SAME_OBJECTIVE_LOCAL_FIXED_POINT_CERTIFICATE")


def rigidity(path,test):
    data=[]
    for row in test:
        m,x,l=case(row)
        o=Objective(m,torch)
        w=l[:,1]-l[:,0]
        stack=[]
        ranks=[]
        for k in (.49,.50,.51):
            p=tensor(k*x+(1-k)*l.mean(1)).requires_grad_()
            j=torch.autograd.functional.jacobian(o.residuals,p,vectorize=True).numpy()*w
            singular=np.linalg.svd(j,compute_uv=False)
            ranks.append(int(np.sum(singular>singular.max(initial=0)*1e-9)))
            stack.append(j)
        _,s,vt=np.linalg.svd(np.concatenate(stack),full_matrices=False)
        rank=int(np.sum(s>s.max(initial=0)*1e-9))
        same=0
        point=.5*x+.5*l.mean(1)
        e=m.vector(point)
        if rank<m.nv and len(vt)==m.nv:
            for v in vt[rank:]:
                p=np.clip(point+.01*w*v,l[:,0],l[:,1])
                q=np.clip(point-.01*w*v,l[:,0],l[:,1])
                if max(abs(m.vector(p)-e),abs(m.vector(q)-e))/max(abs(e),1)<=1e-8:
                    same+=1
        data.append(dict(id=row["id"],variables=m.nv,metric_dofs=m.k,cocycle_dofs=m.nv-m.k,
                         stage2_cocycle_column_rank=int(np.linalg.matrix_rank(m.t)),ranks=ranks,
                         shared_jac_rank=rank,stable_null_dimension=same))
    write_csv(path/"rigidity_scope.csv",data)
    cnt=sum(r["stable_null_dimension"]>0 for r in data)
    return dict(direction="I20",status="STOP" if cnt/len(data)<.25 else "CONDITIONAL GO",
                gate1=False,gate2=False,test="NOT_RUN_REDUCED_SOLVER",n=len(data),reducible=cnt,
                reason="原生求解已固定原点；安全共同连续零空间覆盖不足" if cnt/len(data)<.25 else "通过约简可行性，暂未有同质量端到端计时")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("methods",nargs="+")
    args=parser.parse_args()
    torch.set_num_threads(1)
    rows=journal(HOME/"data/solver_inputs.jsonl.gz")
    eligible={k:[r for r in rows if r["fold"]==k and r["status"]=="ADMITTED"] for k in ("train","validation","discovery")}
    panel={r["id"]:r for r in journal(HOME/"data/B_pairs.jsonl")}
    for key in args.methods:
        print("OPTIMIZER START",key,flush=True)
        started=perf_counter()
        p=HOME/key
        p.mkdir(exist_ok=True)
        if min(len(eligible[k]) for k in ("validation","discovery"))<16:
            result=dict(direction=key,status="STOP",gate1=False,gate2=False,test="NOT_RUN",
                        reason="原生求解入口身份未达到最小配对覆盖")
        elif key=="I20":
            result=rigidity(p,eligible["discovery"])
        else:
            if key=="I18":
                curve=fit_update(key,"Learning",eligible["train"],eligible["validation"],p,2000)
                write_csv(p/"optimizer_learning_curve.csv",curve)
                result=evaluate(p,eligible["discovery"],panel,("NativeFD","FixedGD","P6Analytic","Learning","Monotone"),key)
            else:
                report=derivative_checks(eligible["validation"],p)
                if report["passing"]<12:
                    result=dict(direction=key,status="STOP",gate1=False,gate2=False,test="NOT_RUN",
                                reason="原生含分支目标的二阶数值合同未通过",derivative=report)
                else:
                    curve=[]
                    for n in ("Init","Unroll"):
                        curve.extend(fit_update(key,n,eligible["train"],eligible["validation"],p,2000))
                    write_csv(p/"optimizer_learning_curve.csv",curve)
                    result=evaluate(p,eligible["discovery"],panel,("Init","InitFixed","Unroll","P6Analytic","Stage1","Stage2Ref"),key)
                    result["derivative"]=report
        dump(p/"result.json",result | dict(wall_s=perf_counter()-started))
        print("OPTIMIZER RESULT",key,result["status"],flush=True)


if __name__=="__main__":main()
