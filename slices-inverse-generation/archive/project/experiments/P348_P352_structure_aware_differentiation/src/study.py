"""Local study paths and raw-objective context. Historical libraries are read only."""
from pathlib import Path
from hashlib import sha256
import numpy as np
from common import rows,out,md,jd,sh,states,bit,args,error,dump
from algebra import OrderedTree
from slices.core import SLICES

R=Path(__file__).resolve().parents[1]
H=R.parent/"P338_P342_p96_dependency_solver_optimization"
Q=R.parent/"P343_P347_gfnff_gradient_solver_discovery"
P=R.parent/"P314_P337_p96_reconstruction_optimization"
A=R/"P348_stage2_objective_audit"
B=R/"P349_jacobian_sparsity_analysis"
C=R/"P350_derivative_implementations"
D=R/"P351_lbfgsb_integration"
E=R/"P352_independent_confirmation"
P6=Path("@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_sli2cry_p6")
GROUPS={1:(0,0,0),21:(0,1,1),22:(0,1,0),23:(0,0,1),3:(0,1,2)}
def digest(x):
    a=np.asarray(x,dtype=np.float64)
    return sha256(a.tobytes()).hexdigest()
class Context:
    def __init__(self, a, opts=None):
        self.a=a
        _,n,T,s,w,self.c0, self.U,self.n,self.paths,self.span,p,up,cp,self.kc,self.ku,L,atoms,weight,rep,ltype,M=a
        self.opt=opts
        self.group=np.array(GROUPS[ltype],int)
        self.k=max(self.group)+1
        self.d=self.k+3*(n-1)
        s=np.asarray(s,dtype=int)
        self.i=s[0];self.j=s[1]
        self.diag=self.i==self.j
        self.targ=np.asarray(T)[self.i,self.j]
        self.weights=np.where(self.diag,1,np.asarray(w)*weight)
        self.pairs=np.asarray(p if rep else [],dtype=int).reshape(-1,2)
        self.cut,self.sig=np.asarray(up if rep and len(p) else [],dtype=float).reshape(-1,2).T
        self.bsig=np.asarray(cp)[self.i[self.diag],1] if self.diag.any() else np.empty(0)
        self.M=M;self.L=L;self.ncyc=len(self.c0)
        # This splitting is only for the symbolic model. The native BLAS still evaluates a single product.
        self.K=self.U[:,:self.ncyc]
        self.V=self.U[:,self.ncyc:]
        self.tree=OrderedTree(self.n,self.paths,self.span)
        self.P=self.tree.matrix(len(self.U))
        self.species=atoms
    def inputs(self, x):
        m,v=SLICES.convert_params(x,3,self.n-1,self.a[19],self.M)
        t=np.vstack((self.c0,v)) if v is not None else self.c0
        return m,self.U@t
    def residual(self,x):
        g,a=self.inputs(x)
        q=((a@g)@a.T)[self.i,self.j]
        z=self.tree.lift(a)@self.L
        r=np.linalg.norm(z[self.pairs[:,0]]-z[self.pairs[:,1]],axis=1)
        return np.r_[q-self.targ,q[self.diag],r]
    def support(self):
        """Conservative graph of the exact real formulas using exact-zero coefficients only."""
        gmask=np.not_equal(self.M,0)
        off=self.K!=0
        potential=(off.astype(np.int32)@(self.c0!=0).astype(np.int32))>0
        vmask=self.V!=0
        potential |= np.any(vmask,axis=1)[:,None]
        def geom_support(i,j):
            p=potential[i,:,None]&potential[j,None,:]&gmask
            met=np.zeros(self.k,dtype=bool)
            for c,h in np.argwhere(p):met[self.group[c]]=met[self.group[h]]=True
            src=vmask[i,:,None]&(gmask@potential[j])[None,:]
            dst=vmask[j,:,None]&(gmask@potential[i])[None,:]
            return np.r_[met,(src|dst).ravel()]
        q=np.stack([geom_support(i,j) for i,j in zip(self.i,self.j,strict=True)])
        result=[q,q[self.diag]]
        if len(self.pairs):
            p=self.P[self.pairs[:,0]]-self.P[self.pairs[:,1]]
            w=((p!=0).astype(np.int32)@vmask.astype(np.int32))>0
            result.append(np.column_stack((np.zeros((len(p),self.k),dtype=bool),np.repeat(w,3,axis=1))))
        return np.concatenate(result)

def panel():
    for r,t in states():
        yield r,t,Context(args(t),t["opts"])

def bootstrap(a,b,labels):
    from collections import defaultdict
    from random import Random
    p=defaultdict(list)
    for x,y,z in zip(a,b,labels,strict=True):p[z].append((x,y))
    rnd=Random(348352)
    groups=list(p.values())
    vals=[]
    for _ in range(20000):
        pool=[z for g in groups for z in rnd.choices(g,k=len(g))]
        vals.append(1-sum(z[0] for z in pool)/sum(z[1] for z in pool))
    return dict(reduction=1-sum(a)/sum(b),lo=float(np.quantile(vals,.025)),hi=float(np.quantile(vals,.975)))
