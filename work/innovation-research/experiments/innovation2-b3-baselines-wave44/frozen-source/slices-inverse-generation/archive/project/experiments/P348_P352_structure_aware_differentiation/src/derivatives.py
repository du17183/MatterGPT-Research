"""Derivative arms for the original Stage2 objective. Everything runs in CPU FP64."""
import ctypes as ct
from collections import Counter
from time import perf_counter_ns
import numpy as np
from scipy.optimize._numdiff import _adjust_scheme_to_bounds,approx_derivative
from slices.core import SLICES
from geometry import GeometryObjective
from study import R,Context,bit

def exact_step_points(x,lo,hi,step=1e-8):
    # Mirror SciPy's abs_step path including a rounded-to-zero replacement.
    x=np.asarray(x,dtype=np.float64)
    eps=np.finfo(float).eps
    a=np.full_like(x,step)
    zero=(x+a)==x
    if zero.any():
        sg=np.where(x>=0.,1.,-1.)
        a[zero]=(np.sqrt(eps)*sg*np.maximum(1.,abs(x)))[zero]
    h,_=_adjust_scheme_to_bounds(x,a,1,"1-sided",lo,hi)
    p=np.broadcast_to(x,(len(x),len(x))).copy()
    i=np.arange(len(x))
    p[i,i]+=h
    return p,p[i,i]-x

class GeometryDerivatives:
    def __init__(self,c):
        self.c=c
        self.p6=None
        self.plain=SLICES(relax_model="none")
        self.ordered=SLICES(relax_model="none")
        self.ordered.get_coordinates=lambda a,*u:c.tree.lift(a)
        self.csr_support=None
        self.tr=Counter()
        self.l0_dvdz=(c.P[c.pairs[:,0]]-c.P[c.pairs[:,1]])@c.V
        self.sig_bond=np.zeros(len(c.i))
        self.sig_bond[c.diag]=c.bsig
        self.c_api=None
    def begin(self):
        self.tr.clear()
    def native(self,x,assembly="D01"):
        self.tr["native_scalar_F"]+=1
        return (self.ordered if assembly=="D01" else self.plain).func(x,*self.c.a)
    def p6_prepare(self):
        if self.p6 is None:self.p6=GeometryObjective(self.c.a)
        return self.p6
    def physical(self,x):
        c=self.c
        G,A=c.inputs(x)
        ag=A@G
        q=(ag@A.T)[c.i,c.j]
        X=c.tree.lift(A)@c.L
        delta=X[c.pairs[:,0]]-X[c.pairs[:,1]]
        r=np.sum(delta**2,axis=1)**.5
        return G,A,ag,q,delta,r
    def jacobian(self,x,need_sparse=False):
        """Full Jacobian for raw residuals (before the outer loss derivatives)."""
        c=self.c
        self.tr["analytic_J"]+=1
        G,A,ag,q,delta,r=self.physical(x)
        dg=(np.eye(c.k)[c.group]/x[:c.k][c.group,None])
        dmetric=.5*G[:,:,None]*(dg[:,None,:]+dg[None,:,:])
        Jm=np.einsum("ti,ijk,tj->tk",A[c.i],dmetric,A[c.j])
        Jz=c.V[c.i,:,None]*ag[c.j,None,:]+c.V[c.j,:,None]*ag[c.i,None,:]
        jgram=np.column_stack((Jm,Jz.reshape(len(q),c.d-c.k)))
        normalized=np.zeros_like(delta)
        good=r>0.
        normalized[good]=delta[good]/r[good,None]
        rj=self.l0_dvdz[:,:,None]*(normalized@c.L.T)[:,None,:]
        jr=np.column_stack((np.zeros((len(r),c.k)),rj.reshape(len(r),c.d-c.k)))
        J=np.concatenate((jgram,jgram[c.diag],jr))
        if need_sparse:
            from scipy.sparse import csr_matrix
            return csr_matrix(J)
        return J
    def multipliers(self,q,r):
        c=self.c
        gram=2*c.weights*(q-c.targ)
        qd=q[c.diag]
        cb=qd>1e-10
        bond=np.zeros_like(qd)
        bond[cb]=-24*c.kc*(c.bsig[cb]/np.sqrt(qd[cb]))**12/qd[cb]
        ar=(r>1e-8)&(r<c.cut)
        dist=np.zeros_like(r)
        dist[ar]=-48*c.ku*(c.sig[ar]/r[ar])**12/r[ar]
        return np.r_[gram,bond,dist]
    def analytic(self,x):
        _,_,_,q,_,r=self.physical(x)
        return self.jacobian(x).T@self.multipliers(q,r)
    def active_branch(self,x):
        c=self.c
        _,_,_,q,_,r=self.physical(x)
        return np.r_[q[c.diag]>1e-10,r>1e-8,np.maximum(r,1e-8)<c.cut]
    def uncovered(self,x):
        self.tr["repulsion_block_calls"]+=1
        c=self.c
        _,A=c.inputs(x)
        X=c.tree.lift(A)@c.L
        r=np.maximum(np.sum((X[c.pairs[:,0]]-X[c.pairs[:,1]])**2,axis=1)**.5,1e-8)
        hit=r<c.cut
        return float(np.sum((4*c.ku)*(c.sig[hit]/r[hit])**12))
    def hybrid(self,x,lo,hi):
        c=self.c
        _,_,_,q,_,r=self.physical(x)
        mol=self.multipliers(q,r)
        if r.size:mol[-len(r):]=0
        an=self.jacobian(x).T@mol
        if r.size:
            # Metric structural zeros remain exact. Every cocycle column uses shared native L0.
            def b(z):return self.uncovered(np.r_[x[:c.k],z])
            an[c.k:]+=approx_derivative(b,x[c.k:],f0=b(x[c.k:]),method="3-point",
                                       abs_step=1e-6,bounds=(lo[c.k:],hi[c.k:]))
        return an
    def cpp_state(self):
        c=self.c
        if self.c_api is None:
            lib=ct.CDLL(str(R/"build/batch_reduce.so"))
            f=lib.reduce_many
            f.argtypes=[ct.c_size_t]*3+[ct.c_void_p]*7+[ct.c_double,ct.c_double,ct.c_void_p]
            f.restype=None
            static=[np.ascontiguousarray(x,dtype=np.float64) for x in (c.weights,c.targ,self.sig_bond)]
            static+=[np.ascontiguousarray(c.diag,dtype=np.uint8)]
            static.extend(np.ascontiguousarray(x,dtype=np.float64) for x in (c.cut,c.sig))
            f.argtypes=[ct.c_size_t]*3+[ct.c_void_p]*8+[ct.c_double,ct.c_double,ct.c_void_p]
            self.c_api=f,static
        return self.c_api
    def batch(self,pts,policy="ordered_c"):
        c=self.c
        m=len(pts)
        metric=np.empty((m,3,3))
        periodic=np.empty((m,len(c.U),3))
        periodic[:,:c.ncyc]=c.c0
        for i,x in enumerate(pts):
            metric[i],v=SLICES.convert_params(x,3,c.n-1,c.a[19],c.M)
            if v is not None:periodic[i,c.ncyc:]=v
        arcs=c.U@periodic
        gram=((arcs@metric)@arcs.transpose(0,2,1))[:,c.i,c.j]
        if len(c.pairs):
            z=np.zeros((m,c.n,3))
            for v,p,j,sg in c.tree.plans:
                z[:,v]=z[:,p]+arcs[:,j] if sg>0 else z[:,p]-arcs[:,j]
            w=z@c.L
            delta=w[:,c.pairs[:,0]]-w[:,c.pairs[:,1]]
            r=np.sum(delta**2,axis=2)**.5
        else:r=np.empty((m,0))
        self.tr["batch_calls"]+=1
        self.tr["batch_trial_points"]+=m
        self.tr["working_array_estimated_bytes"]=max(self.tr["working_array_estimated_bytes"],m*len(c.U)**2*8+
                                                       metric.nbytes+periodic.nbytes+arcs.nbytes+gram.nbytes+r.nbytes)
        if policy=="ordered_c":
            fn,static=self.cpp_state()
            qa=np.ascontiguousarray(gram,dtype=np.float64);rr=np.ascontiguousarray(r,dtype=np.float64)
            o=np.empty(m,dtype=np.float64)
            fn(m,len(c.i),len(c.pairs),qa.ctypes.data,rr.ctypes.data,*[x.ctypes.data for x in static],c.kc,c.ku,o.ctypes.data)
            return o
        terms=(gram-c.targ)**2
        terms[:,c.diag]+=4*c.kc*(c.bsig/np.sqrt(np.maximum(gram[:,c.diag],1e-10)))**12
        terms[:,~c.diag]*=c.weights[~c.diag]
        v=np.maximum(r,1e-8)
        extra=np.where(v<c.cut,4*c.ku*(c.sig/v)**12,0.)
        return np.add.accumulate(np.column_stack((np.zeros(m),terms,extra)),axis=1)[:,-1]
    def vector_forward(self,x,lo,hi,policy="ordered_c"):
        pts,dx=exact_step_points(x,lo,hi)
        f0=self.native(x)
        result=self.batch(pts,policy)
        return f0,np.divide(result-f0,dx,out=np.zeros_like(dx),where=dx!=0)
    def adaptive(self,x,lo,hi,mode="relative"):
        f0=self.native(x)
        if mode=="scaled":h=np.sqrt(np.finfo(float).eps)*np.maximum(1.,abs(x))
        elif mode=="relative":h=np.sqrt(np.finfo(float).eps)*np.maximum(.1,abs(x))
        elif mode=="central":h=1e-6
        else:h=1e-8
        return f0,approx_derivative(self.native,x,f0=f0,method="3-point" if mode=="central" else "2-point",abs_step=h,bounds=(lo,hi))
