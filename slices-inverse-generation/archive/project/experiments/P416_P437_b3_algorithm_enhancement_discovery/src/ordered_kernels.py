"""Independently selectable B3 preprocessing and exact-storage prototypes."""
import ctypes as ct
from functools import lru_cache
from time import perf_counter
import subprocess

import numpy as np
from kernel import Kernel
from study import SLICES
from registry import ROOT

PAIRS=((0,1),(0,2),(1,2))


def compile_aot():
    path=ROOT/'runtime/ordered_metric.so'
    cmd=['gcc','-std=c11','-O3','-shared','-fPIC','-march=x86-64','-ffp-contract=off','-fno-fast-math',
         str(ROOT/'src/ordered_metric.c'),'-lm','-o',str(path)]
    started=perf_counter()
    done=subprocess.run(cmd,text=True,capture_output=True,check=False)
    (ROOT/'logs/aot_compiler.log').write_text(' '.join(cmd)+'\n'+done.stdout+done.stderr)
    done.check_returncode()
    return perf_counter()-started


@lru_cache(maxsize=1)
def load_aot():
    library=ct.CDLL(str(ROOT/'runtime/ordered_metric.so'))
    fn=library.fill_metric
    fn.argtypes=[ct.c_size_t,ct.c_size_t]+[ct.c_void_p]*4
    fn.restype=None
    return fn


class OrderedMetric(Kernel):
    def __init__(self,c,mode='numpy'):
        super().__init__(c)
        self.mode=mode
        self.coeff=np.array([c.M[i,j]/np.sqrt(c.M[i,i])/np.sqrt(c.M[j,j]) for i,j in PAIRS])
        self.group=np.asarray(c.group,dtype=np.intc)
        self.i_unique,self.i_inverse=np.unique(c.i,return_inverse=True)
        self.small_U=None
        with np.errstate(over='ignore',invalid='ignore'):
            single=c.U.astype(np.float32)
        if np.array_equal(c.U.view(np.uint64),single.astype(np.float64).view(np.uint64)):
            self.small_U=single

    def metric(self,pts):
        c=self.c
        if self.mode=='loop':
            return np.array([SLICES.convert_params(x,3,c.n-1,c.a[19],c.M)[0] for x in pts])
        n=pts.shape[0]
        out=np.empty((n,3,3),dtype=np.float64)
        if self.mode=='aot':
            pts=np.ascontiguousarray(pts,dtype=np.float64)
            load_aot()(n,pts.shape[1],pts.ctypes.data,self.group.ctypes.data,self.coeff.ctypes.data,out.ctypes.data)
            return out
        d=pts[:,self.group]
        v=np.sqrt(d)
        for i in range(3):out[:,i,i]=d[:,i]
        for a,(i,j) in zip(self.coeff,PAIRS):
            if self.mode=="broadcast":
                a=c.M[i,j]/np.sqrt(c.M[i,i])/np.sqrt(c.M[j,j])
            out[:,i,j]=(a*v[:,i])*v[:,j]
            out[:,j,i]=out[:,i,j]
        return out

    def batch(self,pts,policy='ordered_c'):
        if policy!='ordered_c':
            return super().batch(pts,policy)
        c=self.c
        n=len(pts)
        metric=self.metric(pts)
        periodic=np.empty((n,len(c.U),3),dtype=np.float64)
        periodic[:,:c.ncyc]=c.c0
        periodic[:,c.ncyc:]=pts[:,c.k:].reshape(n,len(c.U)-c.ncyc,3)
        transform=c.U
        if self.mode=='compress' and self.small_U is not None:transform=self.small_U.astype(np.float64)
        if self.mode=='naive32':transform=c.U.astype(np.float32).astype(np.float64)
        arcs=transform@periodic
        if self.mode=='gather':
            gram=((arcs[:,self.i_unique]@metric)@arcs.transpose(0,2,1))[:,self.i_inverse,c.j]
        else:
            gram=((arcs@metric)@arcs.transpose(0,2,1))[:,c.i,c.j]
        if len(c.pairs):
            z=np.zeros((n,c.n,3))
            for v,p,j,sg in c.tree.plans:
                z[:,v]=z[:,p]+arcs[:,j] if sg>0 else z[:,p]-arcs[:,j]
            w=z@c.L
            delta=w[:,c.pairs[:,0]]-w[:,c.pairs[:,1]]
            r=np.sum(delta**2,axis=2)**.5
        else:r=np.empty((n,0),dtype=np.float64)
        self.tr['batch_calls']+=1
        self.tr['batch_trial_points']+=n
        self.tr['working_array_estimated_bytes']=max(self.tr['working_array_estimated_bytes'],int(
            n*len(c.U)*(len(self.i_unique) if self.mode=='gather' else len(c.U))*8+
            metric.nbytes+periodic.nbytes+arcs.nbytes+gram.nbytes+r.nbytes))
        fn,static=self.cpp_state()
        qa=np.ascontiguousarray(gram,dtype=np.float64)
        rr=np.ascontiguousarray(r,dtype=np.float64)
        y=np.empty(n,dtype=np.float64)
        fn(n,len(c.i),len(c.pairs),qa.ctypes.data,rr.ctypes.data,*[x.ctypes.data for x in static],c.kc,c.ku,y.ctypes.data)
        return y
