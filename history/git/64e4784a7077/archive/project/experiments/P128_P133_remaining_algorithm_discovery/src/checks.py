"""Mechanism smoke tests and Direction-specific admission evidence."""
from collections import defaultdict
from itertools import islice
from math import pi

import networkx as nx
import numpy as np
from scipy.cluster.vq import kmeans2
import torch
from torch import nn

from common import SEED, dump
from network import GeometryNet, Spec, float_pack, subset, cell_chart, reconstruct, orient, wrap
from targets import build_pretext, objective
from prep125 import translation_residual
from gauge124 import cycles, tree_build


def toy():
    f=np.array([[.17,.2,.11],[.56,.4,.2],[.80,.2,.53],[.37,.05,.58]])
    h=np.array([[5.,0,0],[.2,5,0],[.4,.3,6]])
    y=f+np.array([[.02,.005,.01],[-.02,.005,-.04],[.007,-.02,.005],[-.01,.006,.01]])
    return dict(symbols=["Na","Cl","Cl","Na"],F0=f.tolist(),H0=h.tolist(),Y=y.tolist(),HY=h.tolist(),
                edges=[(0,1,[0,0,0]),(0,1,[0,0,-1]),(1,2,[1,0,0]),(2,3,[0,-1,0]),(1,3,[0,0,0]),(3,3,[0,1,0])])


def net_smoke():
    spec=Spec(route="equiv_dual")
    model=GeometryNet(spec).double()
    torch.manual_seed(SEED)
    for p in model.parameters():
        with torch.no_grad():
            p.add_(.015*torch.randn_like(p))
    source=toy()
    def run(r):
        data = subset(float_pack([r]),slice(None))
        b={k:x.double() if x.is_floating_point() else x for k,x in data.items()}
        y=model(b)
        return y,y.f.detach(),orient(y.c,b["h"],cell_chart(b["h"])).detach(),b
    o,x,h,b=run(source)
    shift=np.array([.274,-.15,.38])
    _,p,g,_=run(source|{"F0":np.array(source["F0"])+shift})
    torch.testing.assert_close(p-x,torch.from_numpy(shift).reshape(1,1,3).expand_as(p),atol=2e-7,rtol=0)
    torch.testing.assert_close(g,h,atol=2e-7,rtol=0)
    k=np.array([[1,-2,0],[-1,0,2],[0,2,3],[3,0,-1]])
    shifted=[(i,j,np.array(v)+k[i]-k[j]) for i,j,v in source["edges"]]
    _,p,g,_=run(source|{"F0":np.array(source["F0"])+k,"edges":shifted})
    torch.testing.assert_close(p-x,torch.from_numpy(k).expand_as(p).double(),atol=2e-7,rtol=0)
    torch.testing.assert_close(g,h,atol=2e-7,rtol=0)
    Q,_=np.linalg.qr(np.array([[2,3,4],[5,7,8],[9,1,2.]]))
    _,p,g,_=run(source|{"H0":np.asarray(source["H0"])@Q})
    torch.testing.assert_close(g,EMAIL_REDACTED_numpy(Q),atol=1e-6,rtol=0)
    torch.testing.assert_close(p,x,atol=2e-7,rtol=0)
    perm=[2,0,3,1]
    idx={s:i for i,s in enumerate(perm)}
    reversed_edges=[(idx[j],idx[i],-np.asarray(v)) for i,j,v in source["edges"]]
    _,p,g,_=run(source|{"F0":np.asarray(source["F0"])[perm],"symbols":[source["symbols"][i] for i in perm],
                         "edges":reversed_edges})
    torch.testing.assert_close(g,h,atol=2e-7,rtol=0)
    torch.testing.assert_close(p,x[:,perm],atol=2e-7,rtol=0)
    assert torch.min(torch.linalg.eigvalsh(EMAIL_REDACTED(-1,-2)))>0
    obj=objective(model,o,b)
    obj.backward()
    assert any(p.grad is not None and p.grad.norm()>0 for p in model.parameters())
    assert all(p.grad is None or p.grad.isfinite().all() for p in model.parameters())
    print("SMOKE PBC/gauge/reversal/permutation/rotation/SPD/grad PASS",flush=True)


def pretext_smoke():
    r=toy()
    b=subset(float_pack([r]),slice(None))
    m=GeometryNet(Spec())
    for kind in ("random","topo","multi"):
        torch.manual_seed(SEED)
        v=build_pretext(m,b,torch.Generator().manual_seed(SEED),kind)
        assert v.item()>0 and v.isfinite()
        m.zero_grad()
        v.backward()
        assert any(p.grad is not None and p.grad.norm()>0 for p in m.pre_node.parameters())
    seen=[]
    def capture(_,x):
        inp=x[0]
        seen.append({k:inp[k].clone() for k in ("f","visible","geometry_h","c_input")})
    handle=m.register_forward_pre_hook(capture)
    torch.manual_seed(SEED)
    build_pretext(m,b,torch.Generator().manual_seed(SEED),"multi")
    new=b|{"f":b["f"]+(~seen[0]["visible"])[...,None]*.1234}
    torch.manual_seed(SEED)
    build_pretext(m,new,torch.Generator().manual_seed(SEED),"multi")
    assert all(torch.equal(seen[0][k],seen[1][k]) for k in seen[0])
    blocked=seen[0]["c_input"]==0
    ch=cell_chart(b["h"])
    ch=ch+blocked*.1234
    torch.manual_seed(SEED)
    build_pretext(m,b|{"h":reconstruct(ch)},torch.Generator().manual_seed(SEED),"multi")
    torch.testing.assert_close(seen[0]["geometry_h"],seen[2]["geometry_h"],atol=1e-6,rtol=0)
    handle.remove()
    return {"hidden_coordinates_and_incident_edge_channels":True,"masked_lattice_not_used_to_compute_cartesian_edges":True,
            "initialized_backprop":True}


def periodic_alternate(r):
    n=len(r["symbols"])
    g=nx.MultiGraph()
    g.add_nodes_from((i,{"z":v}) for i,v in enumerate(r["symbols"]))
    g.add_edges_from((i,j) for i,j,_ in r["edges"])
    matcher=nx.algorithms.isomorphism.MultiGraphMatcher(g,g,node_match=lambda a,b:a["z"]==b["z"])
    bol=defaultdict(list)
    for i,j,t in r["edges"]:
        bol[i,j].append(np.array(t))
        bol[j,i].append(-np.array(t))
    ref=np.asarray(r.get("Fref",r["Y"]))
    f=np.asarray(r["F0"])
    base=np.asarray(r["Y"])
    chosen=None
    best=np.square(translation_residual(base-f)).mean()
    for m in islice(matcher.isomorphisms_iter(),64):
        order=[m[i] for i in range(n)]
        if order==list(range(n)):
            continue
        axes=defaultdict(list)
        for (i,j),aa in bol.items():
            bb=bol[m[i],m[j]]
            raw=np.mean(bb,axis=0)-np.mean(aa,axis=0)
            shift=np.rint(raw).astype(int)
            if np.max(abs(raw-shift))>1e-9 or sorted(map(tuple,np.asarray(aa)+shift))!=sorted(map(tuple,bb)):
                break
            axes[i].append((j,shift))
        else:
            gauge={}
            okay=True
            for i in range(n):
                if i in gauge:continue
                gauge[i]=np.zeros(3,int)
                visits=[i]
                for u in visits:
                    for v,d in axes[u]:
                        z=gauge[u]+d
                        if v in gauge:
                            okay=okay and bool(np.array_equal(gauge[v],z))
                        else:
                            visits.append(v)
                            gauge[v]=z
            if okay:
                target=np.empty_like(ref)
                target[order]=ref-np.array([gauge[i] for i in range(n)])
                y=f+translation_residual(target-f)
                error=np.square(translation_residual(y-f)).mean()
                if error+1e-10<best:
                    chosen=y
                    best=error
    return base if chosen is None else chosen


def add_cycles(rows,packed):
    mx=packed["bonds"].shape[1]
    vals=np.zeros((len(rows),4,mx),np.float32)
    error=0.
    independent=0
    for k,r in enumerate(rows):
        n=len(r["symbols"])
        e=np.array([(i,j) for i,j,t in r["edges"]],int).reshape(-1,2)
        if not len(e):continue
        c=cycles(tree_build(e,n,range(len(e))),e)[:4]
        t=np.array([t for i,j,t in r["edges"]])
        f,h=np.asarray(r["F0"]),np.asarray(r["H0"])
        d=(f[e[:,1]]-f[e[:,0]]+t)@h
        error=max(error,float(np.max(np.abs(c@d-(c@t)@h),initial=0)))
        vals[k,:len(c),:len(e)]=c
        independent+=int(len(c)>0)
    packed["cycles"]=torch.from_numpy(vals)
    return {"maximum_analytic_cycle_residual_A":error,"graphs_with_independent_edge_cycle_rows":independent}


def fit_codebook(x):
    # Continuous factorized VQ autoencoder, each codec sees only training residuals.
    m=nn.Sequential(nn.Linear(x.shape[-1],24),nn.GELU(),nn.Linear(24,12))
    d=nn.Sequential(nn.Linear(12,24),nn.GELU(),nn.Linear(24,x.shape[-1]))
    book=nn.Parameter(torch.randn(128,12)*.2)
    opt=torch.optim.AdamW(list(m.parameters())+list(d.parameters())+[book],lr=.002)
    rng=torch.Generator().manual_seed(SEED)
    t=torch.tensor(x,dtype=torch.float32)
    for _ in range(1000):
        batch=t[torch.randint(len(t),(128,),generator=rng)]
        enc=m(batch)
        which=(enc[:,None]-book[None]).square().sum(-1).argmin(-1)
        vec=book[which]
        out=d(enc+(vec-enc).detach())
        loss=(out-batch).square().mean()+.2*(enc.detach()-vec).square().mean()+.03*(enc-vec.detach()).square().mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
    return d(book).detach().numpy()


def build_codes(train,val):
    m=train["mask"]
    coord=wrap(train["y"]-train["f"])[m].numpy()
    lat=(cell_chart(train["hy"])-cell_chart(train["h"])).numpy()
    result={}
    codes={}
    torch.manual_seed(SEED)
    for kind in ("uniform","vae","local","hierarchical"):
        outputs=[]
        metrics=[]
        for index,data in enumerate((coord,lat)):
            if kind=="uniform":
                lo,hi=np.quantile(data,[.02,.98],axis=0)
                if index==0:
                    grid=np.array(np.meshgrid(*[np.linspace(a,b,5) for a,b in zip(lo,hi,strict=True)])).reshape(3,-1).T
                    rows=np.vstack((grid,np.zeros((3,3))))
                else:
                    rows=np.random.default_rng(SEED).uniform(lo,hi,(128,len(lo)))
            elif kind=="vae":
                rows=fit_codebook(data)
            elif kind=="local":
                rows,_=kmeans2(data,128,iter=12,minit="++",seed=SEED)
            else:
                c,idx=kmeans2(data,16,iter=12,minit="++",seed=SEED)
                d,_=kmeans2(data-c[idx],8,iter=12,minit="++",seed=SEED+1)
                rows=(c[:,None]+d[None]).reshape(128,-1)
            t=torch.tensor(rows,dtype=torch.float32)
            outputs.append(t)
            if index==0:
                y=wrap(val["y"]-val["f"])
                err=wrap(y[...,None,:]-t).square().mean(-1)
                metric,which=err.min(-1)
                codes_used=which[val["mask"]]
                frac=(metric*val["mask"]).sum(1)/val["mask"].sum(-1)
                metrics.append(dict(rms=float(frac.sqrt().mean()),occupancy=int(codes_used.unique().numel())))
            else:
                y=cell_chart(val["hy"])-cell_chart(val["h"])
                err=(y[:,None]-t).square().mean(-1)
                metric,which=err.min(-1)
                metrics.append(dict(chart_rms=float(metric.sqrt().mean()),occupancy=int(which.unique().numel())))
        codes[kind]=tuple(outputs)
        result[kind]=metrics
    old=wrap(val["y"]-val["f"]).square().mean(-1)
    base=float(((old*val["mask"]).sum(1)/val["mask"].sum(-1)).sqrt().mean())
    return codes,dict(codecs=result,stage1_rms=base,qualified=[k for k,x in result.items() if x[0]["rms"]<=base])
