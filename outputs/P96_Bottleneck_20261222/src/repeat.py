import ctypes as ct
from pathlib import Path
import json
import numpy as np
import csv
from time import perf_counter as clock
D=Path.cwd()
def read(f):return json.loads(f.read_bytes())
def record(f,row):
 w=csv.DictWriter(f,row.keys())
 if f.tell()==0:w.writeheader()
 w.writerow(row)
name=['Ref','Walk','Stop','One','Join','Index']
def batch(path):
 b=np.fromfile(path,np.int32);n,w,h=map(int,b[:3]);a=b[3:3+n];p=b[3+n:3+n+n*w].reshape(n,w);y=b[3+n+n*w:].reshape(-1,221)
 assert len(y)==n and (y[:,0]==np.arange(1,n+1)).all()
 return n,w,h,a,p,y
import random,pandas as pd
lib=ct.CDLL('./build/repeat.so');fn=lib.sweep
fn.argtypes=[ct.c_int]*3+[ct.c_void_p]*2+[ct.c_int]
arr={f.stem:batch(f) for f in Path('raw/blind_abi').glob('*.bin')};assert len(arr)==14
rng=random.Random(229729);arms=[2,3,4,5];ids=sorted(arr)
with open('raw/repeat.csv','w') as log:
 for rep in range(10):
  rng.shuffle(ids)
  for k in ids:
   n,w,h,at,p,y=arr[k]
   rng.shuffle(arms)
   for j,i in enumerate(arms):
    o=np.zeros((n,220),np.int32)
    def run(count):
     t=clock();q=fn(i,n,w,p.ctypes.data,o.ctypes.data,count)
     wall=clock()-t
     assert q==0 and np.array_equal(o,y[:,1:])
     return wall/count
    run(1)
    record(log,dict(id=k,rep=rep,arm=name[i],idx=j,repeats=30,s=run(30)))
v=pd.read_csv('raw/repeat.csv')
a=v.groupby(['id','arm']).s.median().unstack();print(a.sum());a.to_csv('results/repeat.csv')
z=v.groupby(['rep','arm']).s.sum().unstack()
rng=np.random.default_rng(229729)
bands={r['id']:r['band'] for r in read(D/'config/roster.json')}
ix=np.column_stack([rng.choice([i for i,k in enumerate(a.index) if bands[k]==b],size=(20000,sum(bands[k]==b for k in a.index))) for b in 'SML'])
rr=[]
for b in ['Stop','One','Index']:
 bs=1-a.Join.values[ix].sum(axis=1)/a[b].values[ix].sum(axis=1)
 low,hi=np.quantile(bs,[.025,.975])
 rr.append(dict(arm=b,gain=1-a.Join.sum()/a[b].sum(),lo=low,hi=hi,wins=(a.Join<a[b]).sum(),rwin=(z.Join<z[b]).sum()))
print(pd.DataFrame(rr));pd.DataFrame(rr).to_csv('results/clean_ci.csv',index=False)
