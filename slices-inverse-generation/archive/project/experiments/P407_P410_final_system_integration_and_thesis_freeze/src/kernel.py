"""Batched Stage 2 workspace. Reuse P352's frozen ordered C reduction."""
import ctypes as ct
from time import perf_counter
from pathlib import Path
import numpy as np
from derivatives import GeometryDerivatives
from slices.core import SLICES

ROOT=Path(__file__).resolve().parents[1]

class Kernel(GeometryDerivatives):
    def workspace_row(self):
        c=self.c
        e=len(c.U); m=len(c.i); p=len(c.pairs); n=c.n; d=c.d
        # Upper bound for simultaneous named FP64 buffers and transient array
        # expressions in the ordered path, including the input perturbation row.
        return int(8*(d+9+15*e+2*e*e+3*m+6*n+12*p+8))

    def data(self,pts):
        c=self.c
        n=len(pts)
        metric=np.empty((n,3,3),dtype=np.float64)
        periodic=np.empty((n,len(c.U),3),dtype=np.float64)
        periodic[:,:c.ncyc]=c.c0
        for i,x in enumerate(pts):
            metric[i],v=SLICES.convert_params(x,3,c.n-1,c.a[19],c.M)
            if v is not None:periodic[i,c.ncyc:]=v
        arcs=c.U@periodic
        gram=((arcs@metric)@arcs.transpose(0,2,1))[:,c.i,c.j]
        if len(c.pairs):
            z=np.zeros((n,c.n,3))
            for v,p,j,sg in c.tree.plans:
                z[:,v]=z[:,p]+arcs[:,j] if sg>0 else z[:,p]-arcs[:,j]
            cart=z@c.L
            delta=cart[:,c.pairs[:,0]]-cart[:,c.pairs[:,1]]
            r=np.sum(delta**2,axis=2)**.5
        else:r=np.empty((n,0),dtype=np.float64)
        return metric,periodic,arcs,gram,r

    def evaluate(self,pts,method):
        t=perf_counter()
        if method in ("original","numpy"):
            y=self.batch(pts,"numpy" if method=="numpy" else "ordered_c")
        else:
            c=self.c
            metric,periodic,arcs,gram,r=self.data(pts)
            if method=="pairwise":
                q=(gram-c.targ)**2
                q[:,c.diag]+=4*c.kc*(c.bsig/np.sqrt(np.maximum(gram[:,c.diag],1e-10)))**12
                q[:,~c.diag]*=c.weights[~c.diag]
                v=np.maximum(r,1e-8)
                t2=np.where(v<c.cut,4*c.ku*(c.sig/v)**12,0.)
                y=np.sum(np.concatenate((q,t2),axis=1),axis=1)
            else:
                fn,static=self.cpp_state()
                if method=="unordered":
                    self.unordered_lib=ct.CDLL(str(ROOT/"runtime/reverse_reduce.so"))
                    rev=self.unordered_lib.reduce_many
                    rev.argtypes=fn.argtypes
                    rev.restype=None
                    fn=rev
                qa=np.ascontiguousarray(gram,dtype=np.float64)
                rr=np.ascontiguousarray(r,dtype=np.float64)
                y=np.empty(len(pts),dtype=np.float64)
                fn(len(pts),len(c.i),len(c.pairs),qa.ctypes.data,rr.ctypes.data,
                   *[x.ctypes.data for x in static],c.kc,c.ku,y.ctypes.data)
        self.tr["workspace_bound_bytes"]=max(self.tr["workspace_bound_bytes"],len(pts)*self.workspace_row())
        self.tr["batch_max_s"]=max(self.tr["batch_max_s"],perf_counter()-t)
        return y
