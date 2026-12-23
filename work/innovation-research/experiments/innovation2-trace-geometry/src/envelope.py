"""Continuous step sensitivity. gram_box and site_radius reused from recovery-strain/src/bound.py."""
from common import *
from scipy.optimize import linear_sum_assignment
from scipy.linalg import eigvalsh
eps=1e-6
pairs3=[(1,2),(0,2),(0,1)]
def gram_box(z,avg):
 ratio=1.05;lo,hi=1/ratio,ratio
 if avg:lo,hi=(1+lo)/2,(1+hi)/2
 ll=np.array(z.abc);a,b=ll*lo,ll*hi
 l,h=np.diag(a*a),np.diag(b*b)
 for ang,(i,j)in zip(z.angles,pairs3):
  da=1 if avg else 2
  v=[x*y*np.cos(np.deg2rad(t))for x,y,t in itertools.product((a[i],b[i]),(a[j],b[j]),(ang-da,ang+da))]
  l[i,j]=l[j,i]=min(v);h[i,j]=h[j,i]=max(v)
 return l-eps,h+eps
def site_radius(r):
 l,h=gram_box(r.lattice,True);ix=np.triu_indices(3);l0=math.inf
 G=r.lattice.metric_tensor
 for bits in itertools.product((0,1),repeat=6):
  V=np.zeros((3,3));V[ix]=np.where(bits,h[ix],l[ix])
  V=V+np.triu(V,1).T
  l0=min(l0,float(eigvalsh(V,G)[0]))
 # Hadamard upper bound on volume, generalized eigenvalue lower bound for distances
 return .10*(math.sqrt(np.prod(np.diag(h)))/len(r))**(1/3)/math.sqrt(l0-eps) if l0>eps else math.inf
