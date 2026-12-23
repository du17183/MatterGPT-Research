from bridge import *
from dev import name
from slices._vendor.gfnff.calculator import _lib
base=getattr(_lib,sym);alt=getattr(shim,sym)
for fn in [base,alt]:fn.argtypes=[ct.c_void_p]*8;fn.restype=None
def eval1(label,n,lists,r,flag=0):
 nb=np.zeros((n,42),np.int32)
 for v,adj in lists.items():nb[v-1,:len(adj)]=adj;nb[v-1,-1]=len(adj)
 nb[r-1,-2]=flag
 at=np.full(n,6,np.int32);sc=np.asarray([n,42,1,r],np.int32)
 out=np.zeros(220,np.int32)
 args=[sc.ctypes.data,at.ctypes.data,sc.ctypes.data+4,sc.ctypes.data+8,nb.ctypes.data,sc.ctypes.data+12,out.ctypes.data,out.ctypes.data+800]
 base(*args);truth=out.copy()
 for mode in range(1,6):
  out.fill(-3);begin(mode);alt(*args);c=finish()
  record(f,dict(label=label,arm=name[mode],match=int(np.array_equal(out,truth)),ir20=out[-1],cout20=out[190],first=out[0],**c))
  assert np.array_equal(out,truth) and not c['fallback']
 return truth
with open('raw/cases.csv','w') as f:
 # 8*8*8 copies of a single triangle fill the legacy raw prefix, suppressing a second triangle
 h={1:[2]*8+[4],2:[3]*8,3:[1]*8,4:[5,4],5:[1,5]}
 assert eval1('raw_limit',10,h,1)[-1]==1
 h[1]=[2]*7+[4]
 assert eval1('raw_limit_under',10,h,1)[-1]==2
 h={i:[j for j in range(1,9) if i!=j] for i in range(1,9)}
 v=eval1('twentieth',8,h,2);assert v[-1]==19 and v[190] and v[0]==3
 assert not eval1('early_legacy',8,h,2,1).any()
 assert not eval1('no_round',4,{2:[1,1],1:[3,3],3:[2,2]},2).any()
 h={1:[2,3],2:[3,4],3:[2,4],4:[1,4]}
 assert eval1('same_vertex_set',4,h,1)[-1]==3
print('targeted tests passed')
