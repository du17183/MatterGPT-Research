"""Order-preserving SLICES coordinate plan. Loader and pilot operands are independent."""
from pathlib import Path
import ctypes as ct
from functools import lru_cache
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
library=ct.CDLL(str(ROOT/"build/ordered_stage2.so"))
library.lift_tree.argtypes=[ct.c_int]+[ct.c_void_p]*3
library.lift_tree.restype=None
library.reduce_terms.argtypes=[ct.c_int]+[ct.c_void_p]*5+[ct.c_double]
library.reduce_terms.restype=ct.c_double

class OrderedTree:
    def __init__(self,n,paths,spanning):
        self.n=n
        self.ordered=[]
        self.plans=[]
        path= {int(k)-1:tuple(int(v)-1 for v in chain) for k,chain in paths.items()}
        if set(path)!=set(range(n)) or path[0]!=(0,):
            raise ValueError("Expected one rooted spanning tree")
        lookup={}
        for a,b,l in spanning:
            u,v=int(a)-1,int(b)-1
            key=min(u,v),max(u,v)
            if key in lookup or u==v or not l.startswith("e"):
                raise ValueError("Nonunique spanning edge")
            lookup[key]=(u,v,int(l[1:])-1)
        for i in range(n):
            chain=path[i]
            if not chain or chain[-1]!=i or chain[0]!=0 or len(set(chain))!=len(chain):
                raise ValueError("Invalid root path")
            prefix=[]
            for a,b in zip(chain,chain[1:]):
                u,v,e=lookup[min(a,b),max(a,b)]
                prefix.append((e,1 if a==u else -1))
            self.ordered.append(prefix)
        for i in sorted(range(1,n),key=lambda v:len(path[v])):
            parent=path[i][-2]
            if path[parent]!=path[i][:-1]:raise ValueError("Root prefixes disagree")
            e,sign=self.ordered[i][-1]
            self.plans.append((i,parent,e,sign))
        self.data=np.asarray(self.plans,dtype=np.int32).reshape(-1,4)
        self.max_edge=max((r[2] for r in self.plans),default=-1)
        if any(r[2]<0 for r in self.plans):raise ValueError("Negative arc index")

    def independent(self,arcs):
        out=np.zeros((self.n,3),dtype=np.float64)
        for i,chain in enumerate(self.ordered):
            for e,sign in chain:
                if sign>0:out[i]+=arcs[e]
                else:out[i]-=arcs[e]
        return out

    def parent(self,arcs):
        out=np.zeros((self.n,3),dtype=np.float64)
        for i,p,e,sign in self.plans:
            out[i]=out[p]+arcs[e] if sign>0 else out[p]-arcs[e]
        return out

    def matrix(self,m):
        P=np.zeros((self.n,m))
        for i,chain in enumerate(self.ordered):
            for e,s in chain:P[i,e]+=s
        return P

    def lift(self,arcs):
        arcs=np.ascontiguousarray(arcs,dtype=np.float64)
        if arcs.ndim!=2 or arcs.shape[1]!=3 or len(arcs)<=self.max_edge:
            raise ValueError("Shape inconsistent with compiled tree")
        out=np.empty((self.n,3),dtype=np.float64)
        library.lift_tree(self.n,self.data.ctypes.data,arcs.ctypes.data,out.ctypes.data)
        return out

def lower_terms(base,target,weights,sigma,diag,k):
    rows=[np.ascontiguousarray(r,dtype=np.float64) for r in (base,target,weights,sigma)]
    bits=np.ascontiguousarray(diag,dtype=np.uint8)
    return library.reduce_terms(len(base),*[r.ctypes.data for r in rows],bits.ctypes.data,k)

def point_args(tape):
    args=list(tape["objective_args"])
    for i in (2,5,6,15,20):args[i]=np.asarray(args[i],dtype=float)
    return args
