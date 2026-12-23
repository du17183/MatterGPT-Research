import numpy as np, pandas as pd, random, json, hashlib, networkx as nx, zipfile
from pathlib import Path
r=random.Random(63222);out=[]
Path('data/g').mkdir(exist_ok=True)
def save(uid,fam,band,rows,flag=None):
 n=len(rows);degs=list(map(len,rows));assert max(degs)<=min(n,63)
 ar=np.zeros((n,66),np.int32)
 if flag is not None:ar[:,64]=flag
 for i,row in enumerate(rows):
  ar[i,:len(row)]=row
  ar[i,65]=len(row)
 assert ar[:,:64].max()<=n
 f=Path('data/g/'+uid+'.bin');ar.tofile(f)
 out.append(dict(id=uid,family=fam,band=str(band),n=n,m=sum(degs),dmax=max(degs),dup=sum(len(row)-len(set(row)) for row in rows),sha=hashlib.sha256(ar.tobytes()).hexdigest()))
prior={d['slot'] for d in json.load(open('raw/slot_check.json')) if d['case'] in ('prior','old_generate')}
for t in json.load(open('raw/crystals.json')):
 if t['reason']!='OK':print(t['id'],t['reason']);continue
 if t['hash'] in prior:print(t['id'],'old_generation_slot');continue
 b=np.fromfile('data/abi/'+t['id']+'.bin',np.int32)
 n,w,h=b[:3];p=b[3+n:3+n+n*w].reshape(n,w)
 assert hashlib.sha256(p.tobytes()).hexdigest()==t['hash']
 save(t['id'],'GFN',t['band'],[x[:x[-1]].tolist() for x in p],p[:,-2])
for name in ['NCI1','COIL-DEL','DD']:
 with zipfile.ZipFile('external/'+name+'.zip') as z:
  ind=np.loadtxt(z.open(name+'/'+name+'_graph_indicator.txt'),dtype=int)
  order=np.bincount(ind)[1:];start=np.cumsum(order)-order
  groups=np.array_split(np.argsort(order,kind='stable'),4)
  slots={int(k):(i,[[] for x in range(order[k])]) for i,q in enumerate(groups) for k in r.sample(list(q),12)}
  for line in z.open(name+'/'+name+'_A.txt'):
   a,b=map(int,line.split(b','));k=ind[a-1]-1
   if k in slots:
    assert ind[b-1]==k+1
    slots[k][1][a-start[k]-1].append(int(b-start[k]))
  for k,(i,rows) in slots.items():save(name+'-'+str(k+1),name,'Q'+str(i+1),rows)
for n in [64,256,1024,4096]:
 for f in ['reg3','reg6','lattice','parallel']:
  for seed in [0,1]:
   if f.startswith('reg'):
    g=nx.random_regular_graph(int(f[-1]),n,seed=r.randrange(10**8))
    rows=[[v+1 for v in sorted(g[i])] for i in range(n)]
   elif f=='lattice':rows=[[(i+t)%n+1 for t in [-1,1,-2,2,-3,3]] for i in range(n)]
   else:rows=[[(i+1)%n+1]*2+[(i-1)%n+1,(i+2)%n+1,r.randrange(1,n+1)] for i in range(n)]
   for row in rows:r.shuffle(row)
   save(f+'-'+str(n)+'-'+str(seed),f,n,rows)
v=pd.DataFrame(out);print(v.groupby('family').agg({'n':['size','min','max','sum'],'m':'sum','dmax':'max','dup':'sum','sha':'nunique'}))
print('dups',v[v.sha.duplicated()].id.tolist())
v.to_csv('config/panels.csv',index=False)

