from bench import *
import bench
from worker_strict46 import Deny,Cap
from objective_budget_validated import steps
from scipy.optimize import _lbfgsb
run=ct.CDLL(str(D0/'build/ordered.so')).run
run.argtypes=[ct.c_int]*6+[ct.c_void_p]*6
run.restype=None
codes=['Dense','Slots','Col','Replay','Delta']
qb=bench.fbatch=factory(Kernel.batch,1,0)
qn=bench.fnp=factory(reduce_np,1,0)
Qsolver=bench.runmethod('F')
class Engine:
 def __init__(self,q):
  self.q=q;c=q.c
  n,e,k,m,p=map(int,(c.n,len(c.U),c.k,len(c.i),len(c.pairs)))
  assert c.ncyc==e-n+1 and len(c.tree.plans)==n-1 and k+3*(n-1)==c.d
  assert c.U.shape==(e,e) and c.c0.size==3*c.ncyc and c.L.size==9
  rho=[c.M[i,j]/np.sqrt(c.M[i,i])/np.sqrt(c.M[j,j]) for i,j in [(0,1),(0,2),(1,2)]]
  def cat(dtype,*arrays):return np.concatenate([np.asarray(b,dtype).ravel() for b in arrays])
  self.ri=cat('i4',c.group,c.i,c.j,c.diag,c.tree.plans,c.pairs)
  self.r=cat('f8',c.U.T,c.c0,rho,c.L,c.targ,c.weights,q.sig_bond,c.cut,c.sig,[c.kc,c.ku])
  assert len(self.ri)==3+3*m+4*(n-1)+2*p and len(self.r)==e*e+3*c.ncyc+12+3*m+2*p+2
  self.buf=np.empty(9*e+6*n+3*(n-1)*e+e*e)
  self.args=e,n,k,m,p,self.ri.ctypes.data,self.r.ctypes.data
  self.ws=self.buf.ctypes.data
 def call(self,code,z,st):
  if code in codes:
   assert z.dtype==st.dtype==np.float64 and z.flags.c_contiguous and st.flags.c_contiguous and z.size==st.size==self.q.c.d
   vals=np.empty(z.size+1)
   run(codes.index(code),*self.args,z.ctypes.data,st.ctypes.data,vals.ctypes.data,self.ws)
   return vals
  pts=np.repeat(z[None,:],len(z)+1,axis=0);np.fill_diagonal(pts[1:],st)
  if code=='Qbat':return qb(self.q,pts,'numpy')
  return qn(self.q,*geometry(self.q.c,pts,'Y'))
def check():
 dec=core.SLICES(relax_model='none')
 with open('raw/fixed.csv','w') as f:
  for case in cases():
   x,opt,meta=get(case);q=MapExact(opt,dec);eng=Engine(q)
   with np.load(case[4]/'native.npz') as t:
    xx=t['x'];vals=t['objectives'].reshape(-1,len(x)+1);grad=t['g']
   lo,hi=np.array(opt['bounds']).T
   for code in ['QY']+codes:
    counts=Counter()
    for j,z in enumerate(xx):
     st=steps(z,lo,hi,opt['epsilon'])
     a=eng.call(code,z,st)
     g=(a[1:]-a[0])/(st-z)
     changed=diff(a,vals[j]);dg=diff(g,grad[j])
     counts.update(bad_base=int(changed[0]),bad_f=int(changed[1:].sum()),bad_g=int(dg.sum()),bad_fg=int(dg.any() or changed.any()))
    record(f,meta|dict(arm=code,fg=len(xx),physical=len(xx)*(len(x)+1),**counts))
    if code!='Delta' and counts['bad_fg']:print('error',case[1],code,counts)
   f.flush()
if __name__=='__main__':check()
