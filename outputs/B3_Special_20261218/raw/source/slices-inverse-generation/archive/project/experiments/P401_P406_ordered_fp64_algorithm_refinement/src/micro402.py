"""Initial FG at each newly acquired real P96 context, plus operation-level audit."""
from statistics import median
from time import perf_counter
import json
import numpy as np
from scipy.optimize._numdiff import approx_derivative
from threadpoolctl import threadpool_info,threadpool_limits
from p400_common import put
from study import digest
from objective_budget import steps,points

def compare(a,b):
    a,b=np.asarray(a,dtype=np.float64),np.asarray(b,dtype=np.float64)
    return dict(exact=digest(a)==digest(b),different=int(np.count_nonzero(a.view(np.uint64)!=b.view(np.uint64))),
                abs_max=float(np.abs(b-a).max(initial=0.)),
                rel_max=float((np.abs(b-a)/np.maximum(np.abs(a),np.finfo(float).tiny)).max(initial=0.)))

def inspection(q,pts):
    c=q.c
    G,T,A,g,r=q.data(pts)
    g0=[]; g1=[]; g2=[]; g3=[]; g4=[]; g5=[]
    for x in pts:
        from slices.core import SLICES
        metric,v=SLICES.convert_params(x,3,c.n-1,c.a[19],c.M)
        periodic=np.concatenate((c.c0,v)) if v is not None else c.c0
        arc=np.dot(c.U,periodic)
        gram=np.dot(np.dot(arc,metric),arc.T)[c.i,c.j]
        cart=np.dot(c.tree.lift(arc),c.L)
        if len(c.pairs):
            d=SLICES.all_distances(cart,cart)[c.pairs[:,0],c.pairs[:,1]]
        else:d=np.empty(0)
        g0.append(metric);g1.append(periodic);g2.append(arc);g3.append(gram);g4.append(d)
        # Literal scalar pow operations in input order, followed by scalar additions.
        terms=[]
        sigs=iter(c.bsig)
        for slot,value in enumerate(gram):
            residual=(value-c.targ[slot])**2
            if c.diag[slot]:
                terms.append(residual+(4*c.kc)*(next(sigs)/np.sqrt(max(value,1e-10)))**12)
            else:terms.append(c.weights[slot]*residual)
        for k,value in enumerate(d):
            z=max(value,1e-8)
            terms.append(4*c.ku*(c.sig[k]/z)**12 if z<c.cut[k] else 0.)
        g5.append(terms)
    q0=(g-c.targ)**2
    np_lj=4*c.kc*(c.bsig/np.sqrt(np.maximum(g[:,c.diag],1e-10)))**12
    q0[:,c.diag]+=np_lj
    q0[:,~c.diag]*=c.weights[~c.diag]
    v=np.maximum(r,1e-8)
    extra=np.where(v<c.cut,4*c.ku*(c.sig/v)**12,0.)
    numpy_terms=np.column_stack((q0,extra))
    scalar_terms=np.asarray(g5)
    a=np.add.accumulate(np.column_stack((np.zeros(len(pts)),scalar_terms)),axis=1)[:,-1]
    b=np.add.accumulate(np.column_stack((np.zeros(len(pts)),numpy_terms)),axis=1)[:,-1]
    tests=(("metric",g0,G),("periodic",g1,T),("arcs",g2,A),("gram",g3,g),
           ("distance",g4,r),("term_gram_non_diagonal",scalar_terms[:,:len(c.i)][:,~c.diag],q0[:,~c.diag]),
           ("term_gram_diagonal",scalar_terms[:,:len(c.i)][:,c.diag],q0[:,c.diag]),
           ("term_uncovered",scalar_terms[:,len(c.i):],extra),
           ("same_left_fold_different_terms",a,b),
           ("pairwise_over_frozen_terms",a,np.sum(scalar_terms,axis=1)),
           ("instrumented_scalar_fold_vs_actual",a,np.array([q.native(x) for x in pts])))
    return [dict(step=name,dtype="float64",**compare(l,rr)) for name,l,rr in tests]

def inspect_context(q,x,lo,hi,case,where,index):
    order=np.arange(x.size); shifted=steps(x,lo,hi,1e-8)
    dx=shifted-x
    full=points(x,shifted,order)
    f=q.native(x)
    reference=np.array([q.native(z) for z in full])
    grad=(reference-f)/dx
    assert digest(grad)==digest(approx_derivative(q.native,x,f0=f,method="2-point",abs_step=1e-8,bounds=(lo,hi)))
    random=np.random.default_rng(401406).permutation(order)
    rows=[]
    def trial(name,limit,perm,layout,policy,threads):
        data=np.empty_like(x)
        width=min(limit,x.size)
        starts=[]
        q.begin()
        with threadpool_limits(limits=threads,user_api="blas"):
            for _ in range(3):
                s=perf_counter()
                for i in range(0,x.size,width):
                    ids=perm[i:i+width]
                    data[ids]=q.evaluate(np.array(points(x,shifted,ids),order=layout),policy)
                starts.append(perf_counter()-s)
            actual=sorted(set(r["num_threads"] for r in threadpool_info() if r["user_api"]=="blas"))
        g=(data-f)/dx
        norms=float(np.linalg.norm(grad)*np.linalg.norm(g))
        rows.append(dict(case=case,solver=index,name=name,width=width,dimension=len(x),order=layout,
            policy=policy,requested_blas=threads,actual_blas=actual,seconds=median(starts[1:]),
            gradient_cosine=float((grad@g)/norms) if norms else None,ref_grad_norm=float(np.linalg.norm(grad)),
            test_grad_norm=float(np.linalg.norm(g)),workspace=q.tr["workspace_bound_bytes"],
            objective=compare(reference,data),gradient=compare(grad,g)))
        return data
    values={"scalar":reference,"x":x,"h_actual":dx,"gradient_scalar":grad,"f_base":np.asarray(f)}
    for k in (1,2,4,8,16,32,len(x)):
        trial("ascending",k,order,"C","ordered",1)
    for prefix,perm in (("reverse",order[::-1]),("shuffle",random)):
        for k in (4,16,len(x)):
            for layout in ("C","F"):
                trial(prefix,k,perm,layout,"ordered",1)
    for threads in (1,2,4):
        trial("threads",16,random,"F","ordered",threads)
    for method in ("original","numpy","pairwise","unordered"):
        values[method]=trial(method,len(x),order,"C",method,1)
    put(where/f"micro_{index}.json",dict(case=case,solver=index,tests=rows,
        operations=inspection(q,full),openblas=threadpool_info(),n=x.size))
    np.savez_compressed(where/f"probes_{index}.npz",**values)
