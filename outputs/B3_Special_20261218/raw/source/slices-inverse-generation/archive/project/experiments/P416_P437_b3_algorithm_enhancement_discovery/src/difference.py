"""Alternative finite-difference policies. Whole gradients only reach the solver."""
import numpy as np
from workbench import H, b3, make_shift, stencil_points


def policy(kind):
    """Return the explicit stencil and its conservative whole-FG reservation."""
    dispatch = {
        'scaled': (scaled, 0), 'width': (width, 0), 'group': (group, 0),
        'half': (half, 0), 'richardson': (richardson, 1), 'double_estimate': (double_estimate, 1),
        'richardson_gated': (richardson_gated, 1), 'ulp': (ulp, .25),
        'central': (central, 1), 'simple_clipped_central': (simple_clipped_central, 1),
        'selective': (selective, .25), 'metric_central': (metric_central, .25),
        'evidence': (evidence, .25), 'uniform_2h': (uniform, 1), 'fixed_evidence': (fixed_evidence, .25),
        'progressive': (progressive, .25), 'iteration_schedule': (iteration_schedule, .25),
    }
    if kind=='b3':return b3
    fn,factor=dispatch[kind]
    fn.reserve=lambda d: d+1+(min(d,max(1,d//4)) if factor==.25 else d*factor)
    return fn


def estimate(ev,x,lo,hi,h):
    z=make_shift(x,h,lo,hi)
    f=ev.base(x)
    v=ev.at(x,z,np.arange(len(x)))
    return f,(v-f)/(z-x),{'h':z-x,'delta':v-f}


def scaled(ev,x,lo,hi,**_):
    return estimate(ev,x,lo,hi,H*np.maximum(1.,abs(x)))


def width(ev,x,lo,hi,**_):
    return estimate(ev,x,lo,hi,H*np.maximum(.25,hi-lo))


def group(ev,x,lo,hi,**_):
    h=np.full_like(x,H)
    k=ev.q.c.k
    h[:k]*=max(1.,np.median(hi[:k]-lo[:k]))
    return estimate(ev,x,lo,hi,h)


def half(ev,x,lo,hi,**_):
    return estimate(ev,x,lo,hi,H*.5)


def two(ev,x,lo,hi):
    f,g,meta=estimate(ev,x,lo,hi,H)
    b=make_shift(x,.5*H,lo,hi)
    hh=b-x
    p=(ev.at(x,b,np.arange(len(x)))-f)/hh
    h=meta['h']
    r=(p*h-g*hh)/(h-hh)
    return f,g,p,r


def richardson(ev,x,lo,hi,**_):
    f,g,p,r=two(ev,x,lo,hi)
    return f,r,{'indicator':abs(p-g)}


def double_estimate(ev,x,lo,hi,**_):
    f,g,p,r=two(ev,x,lo,hi)
    return f,p,{'indicator':abs(p-g)}


def richardson_gated(ev,x,lo,hi,**_):
    f,g,p,r=two(ev,x,lo,hi)
    rough=abs(p-g)
    ulp=np.spacing(abs(f))/H
    accept=(rough>64*ulp)&(rough<.02*np.maximum(abs(g),1.))
    return f,np.where(accept,r,g),{'indicator':rough,'refined':np.flatnonzero(accept)}


def small_ids(d):
    return np.arange(max(1,d//4))


def score_ids(score):
    return np.sort(np.argsort(-score,kind='stable')[:max(1,len(score)//4)])


def ulp(ev,x,lo,hi,**_):
    f,g,m=estimate(ev,x,lo,hi,H)
    v=abs(m['delta'])/max(np.spacing(abs(f)),np.finfo(float).tiny)
    ids=score_ids(-v)
    ids=ids[v[ids]<128]
    step=make_shift(x,32*H,lo,hi)
    if ids.size:
        g[ids]=(ev.at(x,step,ids)-f)/(step[ids]-x[ids])
    return f,g,{'ulp_signal':v,'refined':ids}


def central(ev,x,lo,hi,**_):
    hs=np.full_like(x,np.finfo(float).eps**(1/3))
    p,q=stencil_points(x,lo,hi,hs)
    ids=np.arange(len(x))
    f=ev.base(x)
    a,b=p-x,q-x
    y1,y2=ev.at(x,p,ids)-f,ev.at(x,q,ids)-f
    return f,((y1/a)*b-(y2/b)*a)/(b-a),{'one_sided':(np.sign(a)==np.sign(b)).sum()}


def simple_clipped_central(ev,x,lo,hi,**_):
    f=ev.base(x)
    h=np.finfo(float).eps**(1/3)
    p=np.clip(x+h,lo,hi)
    q=np.clip(x-h,lo,hi)
    ids=np.arange(len(x))
    return f,(ev.at(x,p,ids)-ev.at(x,q,ids))/(p-q),{}


def repair(ev,x,lo,hi,selection):
    f,g,m=estimate(ev,x,lo,hi,H)
    ids=selection(m)
    sign=np.sign(m['h'][ids])
    # The additional node lies on the opposite side if feasible. Otherwise use
    # a legal forward node farther from the base and reuse the original +h value.
    other=make_shift(x,np.where(x-lo>=8*H,-8*H,8*H),lo,hi)
    a,b=m['h'][ids],other[ids]-x[ids]
    assert np.all(a!=b)
    d2=(ev.at(x,other,ids)-f)/b
    g[ids]=(g[ids]*b-d2*a)/(b-a)
    return f,g,{'refined':ids,'stencil_type':np.where(sign==np.sign(b),'onesided','twosided')}


def selective(ev,x,lo,hi,**_):
    return repair(ev,x,lo,hi,lambda m:score_ids(-abs(m['delta'])))


def metric_central(ev,x,lo,hi,**_):
    return repair(ev,x,lo,hi,lambda m:small_ids(len(x)))


def evidence_impl(ev,x,lo,hi,select):
    f,g,m=estimate(ev,x,lo,hi,H)
    choose=select(m)
    p=make_shift(x,16*H,lo,hi)
    correction=(ev.at(x,p,choose)-f)/(p[choose]-x[choose])
    disagreement=np.abs(correction-g[choose]);indicator=np.full(len(x),np.nan)
    indicator[choose]=disagreement+2*np.spacing(abs(f))/min(H,16*H)
    # Compare the actual branches evaluated on the selected coordinates.
    ref=ev.q.active_branch(x)
    clean=np.array([np.array_equal(ev.q.active_branch(node),ref) for node in _rows(x,p,choose)])
    g[choose[clean]]=correction[clean]
    return f,g,{'refined':choose,'tested_stable':clean,'indicator':indicator}


def _rows(x,p,ids):
    for i in ids:
        q=x.copy();q[i]=p[i];yield q


def evidence(ev,x,lo,hi,**_):
    return evidence_impl(ev,x,lo,hi,lambda m:score_ids(-abs(m['delta'])))


def fixed_evidence(ev,x,lo,hi,**_):
    return evidence_impl(ev,x,lo,hi,lambda m:small_ids(len(x)))


def uniform(ev,x,lo,hi,**_):
    f,g,m=estimate(ev,x,lo,hi,H)
    p=make_shift(x,16*H,lo,hi)
    second=(ev.at(x,p,np.arange(len(x)))-f)/(p-x)
    return f,second,{'indicator':abs(second-g)+2*np.spacing(abs(f))/H}


def progressive(ev,x,lo,hi,previous=None,**_):
    if previous is not None:
        p,_,g=previous
        near=np.linalg.norm(p-np.clip(p-g,lo,hi),np.inf)<.01
        if near:return evidence(ev,x,lo,hi)
    return group(ev,x,lo,hi)


def iteration_schedule(ev,x,lo,hi,call=0,**_):
    return fixed_evidence(ev,x,lo,hi) if call>=16 else group(ev,x,lo,hi)
