from pathlib import Path
import hashlib,json,csv,sys,os
from collections import Counter,defaultdict
from itertools import product
import numpy as np
B=Path(__file__).resolve().parents[1];E=B.parent;T=E/'innovation2-batch12'; H=E/'innovation2-batch13';P=E.parent/'archive/project/experiments'
REF=B.parents[3]/'slices-inverse-generation';R=B/'raw';D=B/'data';C=B/'config';M=B/'models'
def read(p):return json.loads(p.read_bytes())
def save(p,x):
 t=p.with_suffix('.writing');t.write_text(json.dumps(x,ensure_ascii=False,indent=1,allow_nan=False)+'\n');t.replace(p)
def sha(x):return hashlib.sha256(x if isinstance(x,bytes) else x.encode()).hexdigest()
def dumpcsv(p,xx):
 a=list(xx)
 with p.open('w') as f:
  w=csv.DictWriter(f,list(a[0]),lineterminator='\n'); w.writeheader();w.writerows(a)
def rows(p):
 with p.open() as f:yield from csv.DictReader(f)
snap=read(E/'innovation2-wave8/config/c2-snapshot.json');ST=snap['stoi'];IT={v:k for k,v in ST.items()};EL=set(snap['elements'])
LABELS=[''.join(x) for x in product('-o+',repeat=3)]
PAIRS=[(u,v) for v in range(20) for u in range(v+1)]
PHASES=('triclinic','monoclinic','orthorhombic','tetragonal','trigonal','hexagonal','cubic')
def txt(ids):return ' '.join(IT[i] for i in ids[1:-1])
def norm(u,v,j):
 if u>v or (u==v and j>13):return v,u,26-j
 return u,v,j
def encode(s,order=None):
 w=s.split();k=next(i for i,t in enumerate(w) if t.isdecimal());a=next(i for i,t in enumerate(w[:k]) if t in EL)
 atoms=w[a:k];n=len(atoms);assert 1<=n<=20 and all(t in EL for t in atoms)
 if order is None:order=list(range(n))
 assert sorted(order)==list(range(n)) and (len(w)-k)%3==0
 codes=[0]*(n*(n+1)//2); es=[]
 for i in range(k,len(w),3):
  u,v,j=norm(order[int(w[i])],order[int(w[i+1])],LABELS.index(w[i+2]))
  p=v*(v+1)//2+u
  assert not codes[p]&(1<<j),(u,v,j)
  codes[p]|=1<<j;es.append((u,v,j))
 return w[:a],[atoms[order.index(z)] for z in range(n)],codes,es
def decode(head,atoms,codes):
 w=head+atoms
 assert len(codes)==len(atoms)*(len(atoms)+1)//2
 for (u,v),x in zip(PAIRS,codes):
  x=int(x)
  assert x>=0 and x<(1<<(13 if u==v else 27))
  while x:
   j=(x&-x).bit_length()-1;w.extend([str(u),str(v),LABELS[j]]);x^=1<<j
 return ' '.join(w)
def order_atoms(atoms):
 # public lookup fixed for all new conditions
 ranks=read(C/'order.json')
 o=sorted(range(len(atoms)),key=lambda i:(ranks[atoms[i]],atoms[i],i))
 return [o.index(i) for i in range(len(o))]
