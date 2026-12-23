"""Local, SHA-pinned overlays of the published P406 driver and batch kernel."""
import ctypes as ct
from concurrent.futures import ThreadPoolExecutor,as_completed
from functools import lru_cache
from itertools import islice
from pathlib import Path
from threading import local
from time import perf_counter
from types import SimpleNamespace
import gzip,json,subprocess,os

import numpy as np
import objective_budget_validated as frozen
from P403_Budget_Controller import BudgetController
from derivatives import GeometryDerivatives
from kernel import Kernel
from common438 import R,FROZEN,P437,digest,put,csvs
from profile438 import Clock


def signed_source(p):
    table={r['file']:r['sha256'] for r in csvs(R/'manifests/source_identity.csv')}
    key='experiments/'+str(p.relative_to(R.parent))
    assert digest(p)==table[key],key
    return p.read_text()


class BudgetFast(BudgetController):
    def emit(self,event,n=0,**fields):
        if self.journal is None:
            self.events.append({'event':event,'n':n,**fields})
        else:super().emit(event,n,**fields)


def replace_once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)


@lru_cache(maxsize=1)
def code():
    path=FROZEN/'src/objective_budget_validated.py'
    raw=signed_source(path)
    ops={
      'q=Kernel(ctx)':'q=engine.kernel(ctx)',
      'accounting=BudgetController(cap if hard else None,journal=journal)':'accounting=engine.controller(cap if hard else None,journal=journal)',
      'shifted=steps(x,lo,hi,opt["epsilon"])':'shifted=engine.shift(x,lo,hi,opt["epsilon"])',
      'accounting.reserve(len(x)+1)':'engine.invoke("budget_reserve",accounting.reserve,len(x)+1)',
      'accounting.start(n,batch=batch,perturbation=perturbation,line=line)':'engine.invoke("budget_dispatch",accounting.start,n,batch=batch,perturbation=perturbation,line=line)',
      'else:accounting.complete(bad)':'else:engine.invoke("budget_complete",accounting.complete,bad)',
      'accounting.end(full)':'engine.invoke("budget_end",accounting.end,full)',
      'z=float(evaluation(lambda:q.native(x)))':'z=float(engine.invoke("base_scalar_F",evaluation,lambda:q.native(x)))',
      'result=np.empty_like(x)':'result=engine.result(x)',
      'perturb=points(x,shifted,ids)':'perturb=engine.points(x,shifted,ids)',
      'result[ids]=evaluation(lambda:q.evaluate(perturb,kernel),n=len(ids),batch=True,perturbation=True)':
       'out=evaluation(lambda:q.evaluate(perturb,kernel),n=len(ids),batch=True,perturbation=True)\n                    engine.scatter(result,ids,out)',
      'grad=(result-z)/dx':'grad=engine.gradient(result,z,dx)',
      'after=physical_native if native else accounting.used':'after=physical_native if native else accounting.used',
      'f,g=self.sf.fun_and_grad(x)':'f,g=engine.invoke("solver_cache_and_fg",self.sf.fun_and_grad,x)',
      'opt_core(*args)':'engine.invoke("LBFGSB_core",opt_core,*args)',
    }
    for old,new in ops.items():raw=replace_once(raw,old,new)
    return compile(raw,str(path)+'::P438-overlay','exec')


@lru_cache(maxsize=1)
def inner_code():
    path=R.parent/'P348_P352_structure_aware_differentiation/src/derivatives.py'
    raw=signed_source(path);start=raw.index('    def batch(');end=raw.index('    def vector_forward',start)
    block='\n'.join(x[4:] if x.startswith('    ') else x for x in raw[start:end].splitlines())
    block=replace_once(block,'    metric=np.empty((m,3,3))','    start=perf_counter()\n    metric=np.empty((m,3,3))')
    block=replace_once(block,'    arcs=c.U@periodic','    note("data_prepare_metric_and_periodic",start)\n    start=perf_counter()\n    arcs=c.U@periodic')
    block=replace_once(block,'    self.tr["batch_calls"]+=1','    note("geometry_blas_distance",start)\n    start=perf_counter()\n    self.tr["batch_calls"]+=1')
    block=replace_once(block,'        fn(m,len(c.i),len(c.pairs),qa.ctypes.data,rr.ctypes.data,*[x.ctypes.data for x in static],c.kc,c.ku,o.ctypes.data)',
      '        note("batch_bookkeeping_and_contiguity",start)\n        start=perf_counter()\n        fn(m,len(c.i),len(c.pairs),qa.ctypes.data,rr.ctypes.data,*[x.ctypes.data for x in static],c.kc,c.ku,o.ctypes.data)\n        note("ordered_reduction",start)')
    return compile(block,str(path)+'::P438-profile','exec')


@lru_cache(maxsize=1)
def load_aot():
    t=perf_counter();lib=ct.CDLL(str(R/'runtime/peripheral.so'))
    for f,args in ((lib.p442_rows,[ct.c_void_p]*4+[ct.c_size_t]*2),
                   (lib.p442_scatter,[ct.c_void_p]*3+[ct.c_size_t]),
                   (lib.p442_grad,[ct.c_void_p,ct.c_void_p,ct.c_double,ct.c_void_p,ct.c_size_t])):
        f.argtypes=args;f.restype=None
    return lib,perf_counter()-t


def compile_aot():
    out=R/'runtime/peripheral.so';start=perf_counter()
    cmd=['gcc','-O3','-shared','-fPIC','-march=x86-64','-fno-fast-math','-ffp-contract=off',str(R/'src/peripheral.c'),'-o',str(out)]
    proc=subprocess.run(cmd,capture_output=True,text=True)
    (R/'logs/compiler.log').write_text(' '.join(cmd)+'\n'+proc.stdout+proc.stderr)
    proc.check_returncode();put(R/'manifests/aot.json',dict(seconds=perf_counter()-start,command=cmd,sha256=digest(out)))


class IndexedKernel(Kernel):
    """Persistent private kernel contexts with unchanged per-row inner arithmetic."""
    def __init__(self,c,engine):
        super().__init__(c);self.e=engine;self.worker_local=local()
        self.pool=None;self.width=engine.n_threads;self.interaction=CounterStat()
    def batch(self,pts,policy='ordered_c'):
        if policy!='ordered_c' or self.width<=1:return super().batch(pts,policy)
        n=len(pts);engine=self.e
        if engine.arm=='dynamic':
            # Frozen geometric work proxy, available before evaluating any row.
            if n*len(self.c.U)**2<62000:return super().batch(pts,policy)
            width=min(self.width,2 if n<40 else 4)
        else:width=self.width
        if self.pool is None:self.pool=ThreadPoolExecutor(max_workers=self.width)
        count=min(width,n);start=perf_counter()
        blocks=[(i*n//count,(i+1)*n//count) for i in range(count)]
        def execute(part):
            begun=perf_counter();a,b=part
            if not hasattr(self.worker_local,'kernel'):
                self.worker_local.kernel=Kernel(self.c)
            q=self.worker_local.kernel
            v=q.batch(pts[a:b],policy)
            return a,b,v,perf_counter()-begun
        futures=[self.pool.submit(execute,block) for block in blocks]
        output=np.empty(n,dtype=np.float64);complete=np.zeros(count,bool);position={a:i for i,(a,b) in enumerate(blocks)}
        try:
            for f in futures if engine.arm=='sync' else as_completed(futures):
                a,b,v,elapsed=f.result();i=position[a]
                if complete[i] or len(v)!=b-a:raise RuntimeError('invalid block commit')
                output[a:b]=v;complete[i]=True
                self.interaction.block(elapsed)
            if not complete.all():raise RuntimeError('incomplete ordered commit')
        finally:
            # No returning or mutating reused points until even failed tasks join.
            for f in futures:
                if not f.done():
                    try:f.result()
                    except Exception:pass
        self.interaction.batch(perf_counter()-start)
        self.tr['batch_calls']+=1;self.tr['batch_trial_points']+=n
        return output
    def close(self):
        if self.pool is not None:self.pool.shutdown(wait=True)


class CounterStat:
    def __init__(self):self.blocks=0;self.batch_wall=0.;self.worker_seconds=0.;self.block_max=0.;self.batches=0
    def block(self,t):self.blocks+=1;self.worker_seconds+=t;self.block_max=max(self.block_max,t)
    def batch(self,t):self.batches+=1;self.batch_wall+=t


@lru_cache(maxsize=1)
def historical_metric():
    import importlib.util
    p=P437/'src/ordered_kernels.py';signed_source(p)
    import sys
    sys.path.insert(0,str(P437/'src'))
    try:
        spec=importlib.util.spec_from_file_location('p437_frozen_metric',p)
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        return m.OrderedMetric
    finally:sys.path.pop(0)


class StrictMetric(Kernel):
    """Reuse only constant factors from the real metric and overwritten buffers."""
    def __init__(self,c,workspace):
        super().__init__(c);self.workspace=workspace;self.factor=None;self.metrics=None;self.periodic=None;self.hits=0
        diag=np.diag(c.M)
        if c.M.shape==(3,3) and np.all(np.isfinite(c.M)) and np.all(diag>0) and np.all((c.group>=0)&(c.group<c.k)):
            self.factor=[c.M[i,j]/np.sqrt(c.M[i,i])/np.sqrt(c.M[j,j]) for i,j in ((0,1),(0,2),(1,2))]
    def batch(self,pts,policy='ordered_c'):
        c=self.c;n=len(pts)
        if policy!='ordered_c' or self.factor is None or not np.all(pts[:,:c.k]>0):return super().batch(pts,policy)
        self.hits+=1
        if self.metrics is None or len(self.metrics)<n or not self.workspace:
            self.metrics=np.empty((n,3,3));self.periodic=np.empty((n,len(c.U),3))
            self.periodic[:,:c.ncyc]=c.c0
        metric=self.metrics[:n];periodic=self.periodic[:n]
        axes=pts[:,c.group];s=np.sqrt(axes)
        for i in range(3):metric[:,i,i]=axes[:,i]
        for factor,(i,j) in zip(self.factor,((0,1),(0,2),(1,2))):
            metric[:,i,j]=(factor*s[:,i])*s[:,j];metric[:,j,i]=metric[:,i,j]
        periodic[:,c.ncyc:]=pts[:,c.k:].reshape(n,len(c.U)-c.ncyc,3)
        arcs=c.U@periodic
        gram=((arcs@metric)@arcs.transpose(0,2,1))[:,c.i,c.j]
        if len(c.pairs):
            z=np.zeros((n,c.n,3))
            for v,p,j,sign in c.tree.plans:z[:,v]=z[:,p]+arcs[:,j] if sign>0 else z[:,p]-arcs[:,j]
            w=z@c.L;delta=w[:,c.pairs[:,0]]-w[:,c.pairs[:,1]];r=np.sum(delta**2,axis=2)**.5
        else:r=np.empty((n,0),dtype=np.float64)
        q=np.ascontiguousarray(gram);dist=np.ascontiguousarray(r);out=np.empty(n)
        fn,static=self.cpp_state()
        fn(n,len(c.i),len(c.pairs),q.ctypes.data,dist.ctypes.data,*[x.ctypes.data for x in static],c.kc,c.ku,out.ctypes.data)
        self.tr['batch_calls']+=1;self.tr['batch_trial_points']+=n
        return out


class Engine:
    def __init__(self,arm,job):
        self.arm=arm;self.job=job;self.n_threads=job.get('threads',len(job.get('cores',[0])));self.timer=Clock() if arm=='profile' else None
        self.buffer=None;self.values=None;self.index=None;self.q=None;self.inner={};self.states=[];self.bytes=0;self.reuses=0
    def kernel(self,ctx):
        if self.arm in ('sync','async','dynamic'):q=IndexedKernel(ctx,self)
        elif self.arm in ('strict_metric','strict_workspace'):q=StrictMetric(ctx,self.arm.endswith('workspace'))
        elif self.arm=='metric_history':q=historical_metric()(ctx,'numpy')
        else:q=Kernel(ctx)
        self.q=q
        if self.arm=='profile':
            scope=dict(np=np,SLICES=__import__('slices.core',fromlist=['SLICES']).SLICES,perf_counter=perf_counter,note=self.note)
            exec(inner_code(),scope);f=scope['batch']
            q.batch=lambda data,policy='ordered_c':self.invoke('batched_objective',f,q,data,policy)
        return q
    def invoke(self,label,fn,*args,**kwargs):
        return self.timer.apply(label,fn,*args,**kwargs) if self.timer else fn(*args,**kwargs)
    def note(self,key,start):
        value=self.inner.setdefault(key,[0.,0]);value[0]+=perf_counter()-start;value[1]+=1
    def controller(self,cap,journal=None):
        cls=BudgetFast if self.arm=='budget_reuse' else BudgetController
        return cls(cap,journal=journal)
    def shift(self,x,lo,hi,e):
        if self.timer and len(self.states)<2 and (not self.states or not np.array_equal(x,self.states[-1])):self.states.append(x.copy())
        return self.invoke('perturbation_step_and_bounds',frozen.steps,x,lo,hi,e)
    def result(self,x):
        if self.arm in ('result_reuse','workspace','budget_reuse','fortran','aot_all','strict_workspace'):
            if self.values is None:self.values=np.empty_like(x)
            return self.values
        return self.invoke('result_allocation',np.empty_like,x)
    def points(self,x,shift,ids):
        if self.arm not in ('points_reuse','workspace','budget_reuse','fortran','aot_rows','aot_all','strict_workspace'):
            if self.timer:
                with self.timer.span('perturbation_copy'):z=np.broadcast_to(x,(len(ids),len(x))).copy()
                with self.timer.span('perturbation_index_scatter'):z[np.arange(len(ids)),ids]=shift[ids]
                return z
            return frozen.points(x,shift,ids)
        n=len(x);m=len(ids)
        if self.buffer is None:
            self.buffer=np.empty((n,n),order='F' if self.arm=='fortran' else 'C');self.index=np.arange(n)
            self.bytes=self.buffer.nbytes+self.index.nbytes
        else:self.reuses+=1
        z=self.buffer[:m]
        if self.arm in ('aot_rows','aot_all'):
            assert z.flags.c_contiguous and x.dtype==np.float64 and ids.dtype==np.int64 and x.flags.c_contiguous and shift.flags.c_contiguous
            lib,_=load_aot();lib.p442_rows(z.ctypes.data,x.ctypes.data,shift.ctypes.data,ids.ctypes.data,n,m)
        else:
            np.copyto(z,x);z[self.index[:m],ids]=shift[ids]
        return z
    def scatter(self,arr,ids,v):
        if self.arm in ('aot_scatter','aot_all'):
            lib,_=load_aot();lib.p442_scatter(arr.ctypes.data,v.ctypes.data,ids.ctypes.data,len(ids))
        else:self.invoke('result_scatter',arr.__setitem__,ids,v)
    def gradient(self,arr,z,dx):
        def go():return (arr-z)/dx
        if self.arm in ('aot_gradient','aot_all'):
            output=np.empty_like(arr);lib,_=load_aot();lib.p442_grad(output.ctypes.data,arr.ctypes.data,z,dx.ctypes.data,len(arr));return output
        return self.invoke('gradient_recovery',go)


def run_fit(fn,x,opt,decoder,mode,arm,original,case,dest,index,job):
    engine=Engine(arm,job)
    shell=dict(vars(frozen));shell['engine']=engine;exec(code(),shell)
    check=perf_counter()
    try:
        a,b,c,receipt=shell['run_fit'](fn,x,opt,decoder,mode+'_original',original,case,dest,True,index)
    finally:
        if isinstance(engine.q,IndexedKernel):engine.q.close()
    workspace=engine.bytes;hits=engine.reuses
    if isinstance(engine.q,StrictMetric):
        hits=engine.q.hits
        if engine.q.metrics is not None:workspace+=engine.q.metrics.nbytes+engine.q.periodic.nbytes
    receipt.update(allocated_workspace_bytes=workspace,workspace_reuses=hits,outer_fit_s=perf_counter()-check)
    if isinstance(engine.q,IndexedKernel):receipt['ordered_worker_stats']=vars(engine.q.interaction)
    if arm=='profile':
        put(dest/f'inner_profile_{index}.json',dict(spans=engine.timer.rows(),inside_objective=engine.inner))
        with gzip.open(dest/f'context_{index}.json.gz','wt',compresslevel=2) as f:
            json.dump(dict(x0=x,states=engine.states,args=opt['args'],opts={k:v for k,v in opt.items() if k not in ('args','callback')}),
                      f,allow_nan=False,default=lambda v:v.tolist())
    return a,b,c,receipt
