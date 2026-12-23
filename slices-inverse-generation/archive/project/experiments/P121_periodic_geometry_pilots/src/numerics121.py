"""Stage 2 solver geometry, gradient checks, and learned scale replay."""
from scipy.optimize import fmin_l_bfgs_b
from common121 import *
sys.path.insert(0,str(SIX/"src"))
from geometry import GeometryObjective

def samples():
    seven=DXL/"experiments/20261121_compute-1_sli2cry_p7"
    eight=DXL/"experiments/20261121_compute-1_sli2cry_p8"
    paths=[SIX/"profiling/solver_inputs.jsonl.gz",seven/"calibration/calibration_contexts.jsonl.gz",
           seven/"calibration/validation_contexts.jsonl.gz",seven/"independent_hard_cases/independent_hard_contexts.jsonl.gz",
           eight/"independent_hard_cases/new_contexts.jsonl.gz"]
    out=[]
    seen=set()
    ledger=[]
    for path in paths:
        for d in jsonlines(path):
            row=dict(id=d["id"],source=str(path))
            k=d.get("input")
            if k is None:
                ledger.append(row|dict(status="MISSING_CONTEXT"));continue
            if d["id"] in seen:
                ledger.append(row|dict(status="DUPLICATE_ID"));continue
            try:
                args=tuple(np.asarray(value) if i in {2,5,6,15,20} else value
                           for i,value in enumerate(k["kwargs"]["args"]))
                cc=composition(Graph.from_edges(args[16],[]))
                b=np.array(k["kwargs"]["bounds"],dtype=float)
                x=np.array(k["start"],dtype=float)
                if not np.isfinite(b).all() or not np.isfinite(x).all() or np.any(b[:,1]<b[:,0]):
                    raise ValueError("unusable bounds or start")
                m=GeometryObjective(args)
                end=np.array(k["end"],dtype=float)
            except (ValueError,KeyError,TypeError,IndexError) as error:
                ledger.append(row|dict(status="BAD_CONTEXT",error=repr(error)));continue
            seen.add(d["id"])
            ledger.append(row|dict(status="BOUND_CONTEXT",fold=fold(cc),dim=len(x),composition=cc))
            out.append(dict(id=d["id"],group=cc,fold=fold(cc),model=m,x=x,end=end,bounds=b,args=args,source=str(path)))
    emit(H/"data/CH_scope.csv",ledger)
    return out

@timer
def C():
    all_=samples()
    data=sorted((r for r in all_ if r["fold"]=="test" and 0<np.count_nonzero(r["bounds"][:,1]>r["bounds"][:,0])<=15),
                key=lambda r:digest("implicit|"+r["id"]))[:30]
    out=[]
    for r in data:
        m=r["model"]
        lo,hi=r["bounds"].T
        free=hi>lo
        width=hi[free]-lo[free]
        center=np.clip((r["x"][free]-lo[free])/width,.08,.92)
        def lifting(z):
            x=lo.copy()
            x[free]+=width*z
            return x
        rng=np.random.default_rng(int(digest("dir|"+r["id"])[:8],16))
        direction=rng.normal(size=len(center));direction/=np.linalg.norm(direction)
        def eg(z):
            value,grad=m.analytic(lifting(z))
            return value,grad[free]*width
        initial_f,g=eg(center)
        row=dict(id=r["id"],dim=len(center),fold=r["fold"],source=r["source"])
        if not np.isfinite(initial_f) or initial_f>1e8:
            out.append(row|dict(status="BAD_NATIVE_START"));continue
        n=len(center)
        d=.00001
        hs=np.array([(eg(center+d*e)[1]-eg(center-d*e)[1])/(2*d) for e in np.eye(n)]).T
        hs=(hs+hs.T)/2
        rho=max(100.,float(np.linalg.norm(hs,2))*3,float(np.linalg.norm(g))*20)
        def solve(theta):
            anchor=center+theta*direction
            def objective(x):
                f,g = eg(x)
                dif=x-anchor
                return f+.5*rho*np.dot(dif,dif),g+rho*dif
            v,obj,info=fmin_l_bfgs_b(objective,center,bounds=[(.0001,.9999)]*n,pgtol=1e-12,factr=1,maxiter=180,maxfun=240)
            good=np.min(np.r_[v-.0001,.9999-v])>1e-6
            return v,obj,info,good
        t=.002
        v,f0,b,ok=solve(0.)
        p,_,a,pok=solve(t);q,_,c,qok=solve(-t)
        s0=m.branch_signature(lifting(v))
        finite=all(np.isfinite(x).all() for x in (p,q,v))
        stationary = all(np.max(np.abs(info["grad"])) <= 1e-3 for info in (a,b,c))
        change=sum(not np.array_equal(s0,m.branch_signature(lifting(x))) for x in (p,q))
        change+=sum(not np.array_equal(s0,m.branch_signature(lifting(v+sign*d*e)))
                    for e in np.eye(n) for sign in (-1,1))
        hessian=np.array([(eg(v+d*e)[1]-eg(v-d*e)[1])/(2*d) for e in np.eye(n)]).T
        hs=(hessian+hessian.T)/2+rho*np.eye(n)
        hmin=float(np.linalg.eigvalsh(hs).min())
        cond=float(np.linalg.cond(hs))
        if not (finite and stationary and ok and pok and qok and hmin>0) or change:
            out.append(row|dict(status="ACTIVE_SET_OR_CURVATURE",branch_changes=change,min_eigen=hmin,cond=cond));continue
        grad=np.linalg.solve(hs,rho*direction)
        fd=(p-q)/(2*t)
        rel=float(np.linalg.norm(grad-fd)/max(np.linalg.norm(fd),1e-9))
        out.append(row|dict(status="PASS" if rel<=1e-4 else "FD_FAIL",rel=rel,min_eigen=hmin,cond=cond,rho=rho,
                             function_calls=b["funcalls"]+a["funcalls"]+c["funcalls"]))
    emit(H/"data/C_gradient.csv",out)
    return dict(status="CONDITIONAL GO" if sum(r["status"]=="PASS" for r in out)>=10 else "STOP",
                statistics=dict(Counter(r["status"] for r in out)),samples=len(out),
                relative_error_max_pass=max((r["rel"] for r in out if r["status"]=="PASS"),default=None),
                scope="proximal anchor derivative in smooth fixed native branch; GFN-FF/neighbor choice/bounds not differentiated")

@timer
def H_opt():
    data=samples()
    fit=defaultdict(list)
    for r in data:
        if r["fold"]!="train":continue
        m=r["model"]; lo,hi=r["bounds"].T
        x=np.clip(r["x"],lo,hi);end=r["end"]
        val,g=m.analytic(x)
        if not np.isfinite(val) or val>1e8:continue
        for k,j in (("metric",slice(m.k)),("cocycle",slice(m.k,len(x)))):
            if len(g[j]):
                scale=np.sqrt((np.abs(x[j]-end[j])+1e-5)/(np.abs(g[j])+1e-6))
                fit[k].extend(scale[np.isfinite(scale)].tolist())
    learned={k:float(np.clip(np.median(v),.005,20.)) for k,v in fit.items()}
    panel=sorted((r for r in data if r["fold"]=="test"),key=lambda r:digest("h121|"+r["id"]))[:48]
    out=[]
    errors=[]
    from pymatgen.core import Structure
    from geometry_data120 import make_matcher,pair
    ma=make_matcher(False)
    for j,r in enumerate(panel):
        lo,hi=r["bounds"].T
        m=r["model"];x=np.clip(r["x"],lo,hi)
        order=("LBFGSB","LearnedDiag") if j%2==0 else ("LearnedDiag","LBFGSB")
        endpoints={}
        outputs={}
        for method in order:
            started=time.perf_counter()
            scale=np.ones(len(x)) if method=="LBFGSB" else np.r_[np.repeat(learned["metric"],m.k),np.repeat(learned["cocycle"],len(x)-m.k)]
            def objective(z):
                v,g=m.analytic(z*scale)
                return v,g*scale
            try:
                z,v,info=fmin_l_bfgs_b(objective,x/scale,bounds=list(zip(lo/scale,hi/scale)),maxiter=120,maxfun=200,
                     pgtol=1e-8,factr=1e7,maxls=25)
                elapsed=time.perf_counter()-started
                w=z*scale
                _,wz,gg=m.unpack(w)
                F=m.s@(m.c+m.t@wz)
                mat=np.linalg.cholesky(gg)
                pre=min(float(pbc_distance(F,mat)),1000.)
                pg=float(np.max(np.abs(w-np.clip(w-m.analytic(w)[1],lo,hi))))
                endpoints[method]=Structure(mat,r["args"][16],F)
                outputs[method]=dict(id=r["id"],source=r["source"],method=method,wall_s=elapsed,v=float(v),min_pbc=pre,
                                 projected_gradient=pg,calls=info["funcalls"],iterations=info["nit"],warn=info["warnflag"])
            except (ValueError,RuntimeError,TypeError,np.linalg.LinAlgError) as exc:
                errors.append(dict(id=r["id"],model=method,error=repr(exc)))
        if len(outputs)!=2:continue
        match,bad=pair(endpoints["LBFGSB"],endpoints["LearnedDiag"],ma)
        for r0 in outputs.values():
            r0.update(mutual_endpoint=match,matcher_asym=bad)
        out.extend(outputs.values())
    emit(H/"data/H_optimizer.csv",out)
    if errors:emit(H/"data/H_failures.csv",errors)
    a={r["id"]:r for r in out if r["method"]=="LBFGSB"}
    b={r["id"]:r for r in out if r["method"]=="LearnedDiag"}
    ratios=[b[k]["wall_s"]/a[k]["wall_s"] for k in a]
    worse=sum(b[k]["v"]>a[k]["v"]+1e-4*max(abs(a[k]["v"]),1.) or b[k]["min_pbc"]<a[k]["min_pbc"]-.05 for k in a)
    pg_worse=sum(b[k]["projected_gradient"]>max(1e-5,1.1*a[k]["projected_gradient"]) for k in a)
    speed=float(np.median(ratios))
    passed=speed<=.9 and not worse and not pg_worse and all(b[k]["mutual_endpoint"] for k in a) and len(a)==len(panel)
    return dict(status="CONDITIONAL GO" if passed else "STOP",fitted_scale=learned,test_planned=len(panel),test_complete=len(a),
           median_time_ratio=speed,mean_ratio_CI=interval(ratios),guard_regressions=worse,projected_gradient_regressions=pg_worse,
           pair_match=sum(r["mutual_endpoint"] for r in b.values()),failed=len(errors),
           median_calls={x:float(np.median([r["calls"] for r in v.values()])) for x,v in (("LBFGSB",a),("LearnedDiag",b))},
           no_same_Stage3_proof=True)
