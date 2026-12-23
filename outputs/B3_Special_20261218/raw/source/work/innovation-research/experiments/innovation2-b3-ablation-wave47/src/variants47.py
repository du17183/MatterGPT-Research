"""W47 local interventions. The solver, epsilon, static variables and accounting come from frozen sources."""
from driver46 import *
from scipy.optimize import _lbfgsb
from resident45 import bind
import ctypes as ct
from worker_strict46 import generic
from concurrent.futures import ThreadPoolExecutor
from time import process_time
from collections import Counter
F=EXPS/'innovation2-b3-confirmation-wave46'
ARMS=['W','N','T','G','GR','R','B','X','Y','Z']
ALL=ARMS+['M','D']
CASES=read(CFG/'locked-inputs.json')
rev=ct.CDLL(str(HOME/'env/reverse_reduce.so')).reduce_many
rev.restype=None
rev.argtypes=[ct.c_size_t]*3+[ct.c_void_p]*8+[ct.c_double,ct.c_double,ct.c_void_p]
def scalar_geometry(c,metric,periodic):
    # Same converted inputs, FP64 GEMMs, tree and norm as the batch kernel; one row per dispatch.
    m=len(metric);gram=np.empty((m,len(c.i)));r=np.empty((m,len(c.pairs)))
    for t in range(m):
        a=c.U@periodic[t]
        gram[t]=((a@metric[t])@a.T)[c.i,c.j]
        if len(c.pairs):
            z=c.tree.lift(a)@c.L
            delta=z[c.pairs[:,0]]-z[c.pairs[:,1]]
            r[t]=np.sum(delta**2,axis=1)**.5
    return gram,r
def packed_geometry(c,metric,periodic):
    arcs=c.U@periodic
    gram=((arcs@metric)@arcs.transpose(0,2,1))[:,c.i,c.j]
    if len(c.pairs):
        z=np.zeros((len(metric),c.n,3))
        for v,p,j,sg in c.tree.plans:
            z[:,v]=z[:,p]+arcs[:,j] if sg>0 else z[:,p]-arcs[:,j]
        w=z@c.L
        delta=w[:,c.pairs[:,0]]-w[:,c.pairs[:,1]]
        r=np.sum(delta**2,axis=2)**.5
    else:r=np.empty((len(metric),0))
    return gram,r
def materialize(c,pts,method):
    m=len(pts);k=c.k
    metric=np.empty((m,3,3));periodic=np.empty((m,len(c.U),3))
    periodic[:,:c.ncyc]=c.c0
    if method in ('X','Y','Z','D'):
        # Only rows with the exact same leading bits can use one FP64 metric.
        share=method in ('X','Z') and m>k and np.all(pts[k:,:k].view(np.uint64)==pts[k,:k].view(np.uint64))
        n=k+1 if share else m
        if method in ('Y','Z'):
            # Direct vectorization, keeping left-associated scalar operations.
            for j,h in enumerate(c.group):metric[:n,j,j]=pts[:n,h]
            for i,j in [(0,1),(0,2),(1,2)]:
                q=c.M[i,j]/np.sqrt(c.M[i,i])/np.sqrt(c.M[j,j])
                metric[:n,i,j]=q*np.sqrt(metric[:n,i,i])*np.sqrt(metric[:n,j,j])
                metric[:n,j,i]=metric[:n,i,j]
        else:
            for j in range(n):metric[j]=core.SLICES.convert_params(pts[j],3,c.n-1,c.a[19],c.M)[0]
        if share:metric[n:]=metric[k]
        periodic[:,c.ncyc:]=pts[:,k:].reshape(m,c.n-1,3)
    else:
        for i,x in enumerate(pts):
            metric[i],v=core.SLICES.convert_params(x,3,c.n-1,c.a[19],c.M)
            if v is not None:periodic[i,c.ncyc:]=v
    return metric,periodic
def geometry(c,pts,method):
    metric,periodic=materialize(c,pts,method)
    return (scalar_geometry if method in ('G','GR') else packed_geometry)(c,metric,periodic)
def reduce_c(q,gram,r,reverse=False):
    c=q.c
    fn,static=q.cpp_state()
    if reverse:fn=rev
    qa=np.ascontiguousarray(gram,dtype=np.float64);rr=np.ascontiguousarray(r,dtype=np.float64)
    o=np.empty(len(qa),dtype=np.float64)
    fn(len(o),len(c.i),len(c.pairs),qa.ctypes.data,rr.ctypes.data,*[x.ctypes.data for x in static],c.kc,c.ku,o.ctypes.data)
    return o
def alternative(arm):
    def batch(self,pts,policy='ordered_c'):
        assert policy=='ordered_c'
        if arm=='M':return Kernel.batch(self,pts,'numpy')
        gram,r=geometry(self.c,pts,arm)
        m=len(pts);e=len(self.c.U)
        self.tr['batch_calls']+=1;self.tr['batch_trial_points']+=m
        self.tr['working_array_estimated_bytes']=max(self.tr['working_array_estimated_bytes'],m*e**2*8+8*m*(9+6*e)+gram.nbytes+r.nbytes)
        return reduce_c(self,gram,r,arm in ('R','GR'))
    return batch
class Shared(Resident):
    def __init__(self):
        super().__init__()
        self.byarm={'B':self.kernel}
        for a in ALL:
            if a not in ('W','N','T','B'):self.byarm[a]=type('Ablation_'+a,(self.kernel,),dict(batch=alternative(a)))
        self.solved={}
    def use(self,a,original=run_fit):
        if (a,original) not in self.solved:
            assert original.__globals__['Kernel'] is Kernel
            self.solved[a,original]=bind(original,Kernel=self.byarm[a])
        return self.solved[a,original]
class MapExact(D01):
    # Generic SciPy map with the same B3 batch objective. No B3 solver adapter.
    cpp_state=Kernel.cpp_state
    def __init__(self,opt,decoder):
        super().__init__(opt,decoder)
        self.sig_bond=np.zeros(len(self.c.i));self.sig_bond[self.c.diag]=self.c.bsig;self.c_api=None
    def evaluate(self,pts,tag):return Kernel.batch(self,pts,'ordered_c')
map_exact=bind(generic,D01=MapExact)
def scipynative(a,dec,x,opt,pool):
    q=(MapExact if a=='T' else D01)(opt,dec)
    prior=dec.get_coordinates
    dec.get_coordinates=lambda v,*unused:q.c.tree.lift(v)
    old=_lbfgsb.setulb;states=hashlib.sha256()
    def watch(*args):
        old(*args)
        record=(tuple(map(int,args[11])),digest(args[1]),float(args[5]),digest(args[6]),tuple(map(int,args[12])),tuple(map(int,args[14])))
        states.update(repr(record).encode())
    _lbfgsb.setulb=watch
    vals=[];ts=[]
    try:z,y,info=scalar_solve(x,opt,q,'A1' if a=='W' else 'A2',pool,vals,ts)
    finally:dec.get_coordinates=prior;_lbfgsb.setulb=old
    assert info['funcalls']==len(vals)==len(ts)*(len(x)+1)
    return z,y,info,dict(rows=len(vals),fg=len(ts),denied=0,trace=states.hexdigest(),values=digest(vals))
def solve47(a,protocol,dec,x,opt,pool,cache,d,label):
    hardcap=protocol=='hard'
    t=clock()
    if a in ('W','N','T'):
        if hardcap:
            z,y,info,h=(map_exact if a=='T' else generic)(x,opt,pool,15000,dec,d,'A1' if a=='W' else 'A2')
        else:z,y,info,h=scipynative(a,dec,x,opt,pool)
        hist={}
    else:
        with cache.lease():
            z,y,info,hist=cache.use(a)(dec.func,x,opt,dec,protocol+'_original',SOLVER,label,d,False,0)
        assert not hist['failure'] and not hist['failed_evaluations'] and not hist['unused_reservation_to_release']
        h=dict(rows=hist['physical_scalar_evaluations'],denied=hist['rejected_complete_fg'],fg=hist['batch_invocations'],trace=hist['trace_sha'],values=hist['objectives_sha'])
    dt=clock()-t
    assert h['rows']==h['fg']*(len(x)+1) and (not hardcap or h['rows']<=15000)
    meta=dict(physical=h['rows'],fg=h['fg'],denied=h['denied'],states=h['trace'],objective_sha=h['values'],x_end=digest(z),final_grad=digest(info['grad']),f_sha=digest(y),task=str(info['task']),warn=int(info['warnflag']),nit=int(info['nit']),solver_s=dt,history=hist,objective=float(y))
    return (z,y,info),meta
