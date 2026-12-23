"""Scoped, lossless P96 post-relax enumeration. No change to the solver or scoring."""
from pathlib import Path
import math,time,os,json
LIMIT=1500000
def screen(cell,n,c):
 import numpy as np
 # Reproduce the original ASE bin width, reciprocal lengths, bin cap and loops.
 recip=np.linalg.norm(np.linalg.pinv(cell).T,axis=1)
 face=np.array([1/x if x>0 else 1 for x in recip])
 width=max(3.,c)
 bins=np.maximum((face/width).astype(int),1)
 while math.prod(map(int,bins))>1_000_000:bins=np.maximum(bins//2,1)
 box=np.ceil(width*bins/face).astype(int)
 return math.prod(2*int(x)+1 for x in box)*n*n
def enumerate_exact(atoms,cut):
 import numpy as np
 from ase.geometry import minkowski_reduce
 # r_ij + v U A with unimodular U. Bound each component via dual norms.
 a=np.array(atoms.cell);p=atoms.get_positions()
 _,u=minkowski_reduce(a)
 u=np.asarray(u,dtype='int64');b=u@a
 if abs(round(np.linalg.det(u)))!=1:raise ArithmeticError('basis')
 inv=np.linalg.inv(b)
 if not np.isfinite(inv).all() or np.linalg.cond(b)>1e7:raise ArithmeticError('basis stability')
 reach=np.ceil(cut*np.linalg.norm(inv,axis=0)+.5+1e-7).astype(int)
 size=2*reach+1
 N=math.prod(map(int,size))
 n=len(atoms);seq=np.arange(n*n)
 first,second=seq//n,seq%n
 delta=p[second]-p[first]
 centers=-np.rint(delta@inv).astype(np.int64)
 keep=[]
 chunk=max(1,min(N,32768//(n*n)))
 for j in range(0,N,chunk):
  v=np.arange(j,min(j+chunk,N),dtype=np.int64)
  rr=np.stack([v%size[0],v//size[0]%size[1],v//(size[0]*size[1])],axis=1)-reach
  shifts=((centers[None,:,:]+rr[:,None,:]).reshape(-1,3)@u)
  pair=np.tile(seq,len(v))
  dv=delta[pair]+shifts.dot(a)
  ds=np.sqrt((dv*dv).sum(axis=1))
  mask=(ds<cut)&((first[pair]!=second[pair])|(shifts!=0).any(axis=1))
  if mask.any():keep.append((pair[mask],ds[mask],shifts[mask]))
 if not keep:return (first[:0],second[:0],np.empty(0),np.empty((0,3),dtype=int))
 k,d,s=[np.concatenate(x) for x in zip(*keep)]
 order=k.argsort(kind='stable')
 return first[k[order]],second[k[order]],d[order],s[order]
def install(original,folder):
 # Only this evaluation module's local binding. Never replace global ASE.
 import numpy as np
 old=original.neighbor_list
 assert old.__module__=='ase.neighborlist'
 def get(q,a,cut,*args,**kw):
  if q!='ijd' or args or kw!={'self_interaction':False} or not np.isscalar(cut) or not np.all(a.pbc):return old(q,a,cut,*args,**kw)
  k=screen(a.cell.array,len(a),cut)
  if k<=LIMIT:return old(q,a,cut,**kw)
  t=time.perf_counter()
  i,j,d,_=enumerate_exact(a,cut)
  with (folder/f'guard-{os.getpid()}.jsonl').open('a') as f:
   f.write(json.dumps(dict(count=len(a),upper=k,cut=float(cut),pairs=len(d),minimum=float(d.min()) if len(d) else None,seconds=time.perf_counter()-t))+'\n')
  return i,j,d
 original.neighbor_list=get
