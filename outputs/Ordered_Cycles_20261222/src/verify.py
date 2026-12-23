# Archival verification without the original SLICES environment.
from pathlib import Path
import numpy as np,pandas as pd,json,hashlib
p=pd.read_csv('config/panels.csv');v=pd.read_csv('results/pergraph.csv')
assert len(p)==215 and p.sha.nunique()==len(p)
n=0
for row in p.itertuples():
 x=Path('data/g/'+row.id+'.bin').read_bytes()
 assert row.sha==hashlib.sha256(x).hexdigest() and len(x)==row.n*66*4
 if row.family!='GFN':continue
 b=np.fromfile('data/abi/'+row.id+'.bin',np.int32)
 size,w,_=b[:3]
 m=b[3+size:3+size+size*w].reshape(size,w)
 t=np.frombuffer(x,np.int32).reshape(-1,66)
 assert size==row.n and np.array_equal(m[:,-2:],t[:,-2:])
 assert all(np.array_equal(z[:z[-1]],a[:z[-1]]) for z,a in zip(m,t))
 y=b[3+size+size*w:].reshape(-1,221)
 assert len(y)==row.n and (y[:,0]==np.arange(1,size+1)).all()
 a=v[(v.id==row.id)&(v.K==500)&(v.U==20)]
 assert len(a)==8 and a.sha.eq(hashlib.sha256(y[:,1:].tobytes()).hexdigest()).all()
 n+=size
assert n==10073
print('215 panel files and',n,'legacy roots verified')

