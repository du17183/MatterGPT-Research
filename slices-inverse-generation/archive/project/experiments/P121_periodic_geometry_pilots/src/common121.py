from pathlib import Path
from collections import Counter,defaultdict
import csv,gzip,hashlib,json,math,os,sys,time

import numpy as np

H=Path(__file__).resolve().parents[1]
E=H.parent
P=E.parent
DXL=P.parent
AUD=E/"P120_periodic_geometry_feasibility"
AMFR=DXL/"experiments/20261120_compute-1_pgcd_amfr_p0/amfr"
SIX=DXL/"experiments/20261121_compute-1_sli2cry_p6"
sys.path.insert(0,str(AUD/"src"))
from geometry_data120 import digest,fold,composition,parse,Graph,equivalent,save,load,emit

def jsonlines(p):
    open_=gzip.open if p.suffix==".gz" else open
    with open_(p,"rt") as f:
        return [json.loads(l) for l in f if l.strip()]

def csvrows(p):
    with p.open() as f:return list(csv.DictReader(f))

def timer(f):
    def wrapped():
        st=time.perf_counter()
        result=f()
        result["wall_s"]=time.perf_counter()-st
        result["GPU_h"]=0
        save(H/"data"/(f.__name__+".json"),result)
        print(f.__name__,result,flush=True)
        return result
    return wrapped

def scaled_axes(g):
    n=len(g.symbols)
    deg=np.zeros(n)
    for u,v,t in g.edges:
        deg[u]+=1
        deg[v]+=1
    return deg

def simple(g):
    from pymatgen.core import Element
    z=np.array([Element(a).Z for a in g.symbols],dtype=float)
    zi=np.array([Element(a).X for a in g.symbols],dtype=float)
    zi=np.where(np.isfinite(zi),zi,2.)
    n=len(z)
    return np.array([n,len(set(g.symbols)),z.mean(),z.std(),z.min(),z.max(),zi.mean(),zi.std()])

def feat(g):
    import networkx as nx
    from voltage_graph import choose_anchors,centroid_normal_form
    n=len(g.symbols)
    deg=scaled_axes(g)
    rank=len(choose_anchors(centroid_normal_form(g))[0])
    bundles=np.array([len(x) for x in g.bundles.values()])
    return np.r_[simple(g),len(g.edges)/n,deg.std(),deg.max(),deg.min(),
        sum(i==j for i,j,t in g.edges)/n,nx.number_connected_components(g.skeleton),
        rank,bundles.max(initial=0),sum(bundles>1)/n]

def aligned():
    return jsonlines(AUD/"data/aligned_v4.jsonl.gz")

def graph(r):
    return Graph.from_edges(r["symbols"],r["edges"])

def interval(x):
    a=np.asarray(x)
    if len(a)<2:return []
    rng=np.random.default_rng(1212026)
    return np.quantile(a[rng.integers(len(a),size=(4000,len(a)))].mean(1),[.025,.975]).tolist()

def wrap(x):
    return (np.asarray(x)+.5)%1-.5

def pbc_distance(F,H):
    from pymatgen.core import Lattice
    from pymatgen.util.coord import pbc_shortest_vectors
    from itertools import product
    l=Lattice(H)
    lr=l.get_lll_reduced_lattice().matrix
    offsets=np.array([x for x in product(range(-2,3),repeat=3) if any(x)])
    m=np.linalg.norm(offsets@lr,axis=1).min()
    if len(F)>1:
        dis=np.linalg.norm(pbc_shortest_vectors(l,F,F),axis=-1)
        dis[np.diag_indices(len(F))]=np.inf
        m=min(m,dis.min())
    return float(m)

def view(F,H,g,rng,stress=True):
    n=len(F)
    Q=np.array([[1,1,0],[0,1,1],[0,0,1]])
    if stress:
        Q=Q[rng.permutation(3)].copy()
        Q[0]*=rng.choice([-1,1])
    else:Q=np.eye(3,dtype=int)
    qi=np.rint(np.linalg.inv(Q)).astype(int)
    assert (Q@qi==np.eye(3)).all()
    a=rng.random(3)
    f=(F+a)@qi
    k=np.floor(f).astype(int)
    order=rng.permutation(n)
    inv=np.argsort(order)
    tv=[(int(inv[i]),int(inv[j]),(np.asarray(t)@qi+k[j]-k[i]).tolist()) for i,j,t in g.edges]
    return (f-k)[order],Q@H,Graph.from_edges([g.symbols[i] for i in order],tv),order,k,Q,a
