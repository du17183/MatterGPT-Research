from pathlib import Path
import sys
Q=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Q.parent/'innovation2-batch14/src'))
from paths14 import *
import math,ast,random
from functools import reduce
from math import gcd
J=Q/'results';K=Q/'config';L=Q/'raw';F=Q/'data'
def key(a):
 a=dict(a);h=reduce(gcd,map(int,a.values()))
 return tuple(sorted((x,int(v)//h) for x,v in a.items()))
def keytext(s):
 return key(Counter(a for a in s.split() if a in EL))
def make(comp):
 order=read(C/'order.json');meta=read(C/'headers.json')
 n=sum(z for t,z in comp)
 good=[j for j in range(1,21//n+1) if str(sorted(j*z for t,z in comp)) in meta]
 m=min(good,key=lambda j:(abs(n*j-10),j)) if good else 1
 atoms=sorted([t for t,z in comp for _ in range(z*m)],key=lambda t:(order[t],t))
 h,ph=meta.get(str(sorted(Counter(atoms).values())),meta.get(str(len(atoms)),meta['fallback']))
 return m,' '.join([h,*atoms,'0']),ph
def hashfile(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for s in iter(lambda:f.read(1048576),b''):h.update(s)
 return h.hexdigest()
def bootstrap(x,y,seed=15777):
 x,y=np.asarray(x,float),np.asarray(y,float)
 ii=np.random.default_rng(seed).integers(0,len(x),(20000,len(x)))
 a=x[ii].sum(1);b=y[ii].sum(1)
 return tuple(np.quantile(a[b>0]/b[b>0],[.025,.975]))
