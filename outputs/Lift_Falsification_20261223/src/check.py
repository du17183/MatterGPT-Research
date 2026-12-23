import numpy as np,ctypes as c,json,os,sys,hashlib,random,csv
from pathlib import Path
modes=['MS2','Cache2','Cache3','Auto','AutoLocal','Tag','TagLocal','KeyJoin','Lift27']
layouts=['block','within','site','random']
def bind(file,name,spec):
 f=getattr(c.CDLL('build/'+file+'.so'),name);f.argtypes=[c.c_void_p if x=='p' else c.c_int for x in spec];f.restype=None;return f
fn=bind('run','measure','ipipiipip');measure=bind('count','measure','ipipiipip')
fixed=bind('fixed','execute','ipiiipip');literal=bind('oracle','oracle','piipp')
def ptr(t):return t.ctypes.data
def oracle(x):
 y=np.full((len(x),220),-1,np.int32);k=np.array([500,20],np.int32)
 literal(ptr(x),len(x),1,ptr(k),ptr(y));return y
def call(m,x,z,p,b,y,rep=1,f=fn):
 d=np.zeros(12,np.int64)
 if m==8:fixed(0,ptr(x),len(x),500,20,ptr(y),rep,ptr(d))
 else:f(m,ptr(x),len(x),ptr(z),p,b,ptr(y),rep,ptr(d))
 return d
def sha(x):return hashlib.sha256(x.tobytes()).hexdigest()
def perm(x,arr):
 n=len(x); y=x[arr].copy()
 inv=np.zeros(n+1,np.int32);inv[arr+1]=np.arange(1,n+1)
 y[:,:64]=inv[y[:,:64]]
 return y
def variants(item):
 p,b,uid=item['p'],item['B'],item['uid']
 a=np.fromfile('data/abi/'+uid+'.bin',np.int32);n,w,h=map(int,a[:3])
 assert n==item['n'] and w==42 and n<=2047
 v=a[3+n:3+n+w*n].reshape(n,w)
 assert sha(v)==item['slot']
 x=np.zeros((n,66),np.int32);x[:,:40]=v[:,:40];x[:,64:]=v[:,40:]
 assert (x[:,65]<=40).all() and ((x[:,:40]>=0)&(x[:,:40]<=n)).all()
 gold=a[3+n+w*n:].reshape(n,221)
 assert (gold[:,0]==np.arange(1,n+1)).all() and sha(gold[:,1:])==item['native']
 k=np.array(item['tags'],np.int32);cells=k//p;sites=k%p
 z=np.column_stack([cells,sites]);rng=np.random.default_rng(int(hashlib.sha256(('123184/'+uid).encode()).hexdigest()[:15],16))
 a=rng.permutation(p)
 orders=[np.arange(n),np.argsort(cells*p+a[sites]),np.argsort(sites*b+cells),rng.permutation(n)]
 for label,o in zip(layouts,orders):
  t=perm(x,o);tags=z[o].copy();ref=oracle(t)
  if label=='block':assert np.array_equal(x,t) and np.array_equal(ref,gold[:,1:]),uid
  yield label,t,tags,ref
def check(uid,x,z,p,b,gold):
 c=[];y=np.empty_like(gold)
 for m in range(len(modes)):
  y.fill(-1);d=call(m,x,z,p,b,y)
  if not np.array_equal(y,gold):
   w=np.argwhere(y!=gold)[0];raise AssertionError([uid,modes[m],w.tolist(),y[tuple(w)],gold[tuple(w)]])
  if m in [3,5]:
   stats=call(m,x,z,p,b,y,1,measure)
   assert np.array_equal(y,gold) and (stats[2:4]==d[2:4]).all()
   c.extend(stats[2:8].tolist())
  if m==8:c.append(int(d[2]))
 return c
def cases():
 rng=random.Random(715083);r=np.random.default_rng(483158)
 for t in range(215):
  b=rng.choice([4,6,8,11,17,27,31,32,33,36,48,63,64,65]);p=rng.choice([2,3,4,5,7,9,12,16])
  if t<5:b,p=[(64,3),(64,16),(32,5),(27,3),(8,5)][t]
  n=b*p;x=np.zeros((n,66),np.int32)
  lib=[rng.sample([(d,k) for d in [-2,-1,0,1,2] for k in range(p)],rng.randint(2,6)) for _ in range(p)]
  for i in range(n):
   j,a=divmod(i,p)
   row=[(j+d)*p+k+1 for d,k in lib[a] if 0<=j+d<b and (t%2==0 or rng.random()>.12)]
   if t%9==0 and i==p and row:row+=row[:1]
   if t%11==0 and i==3:row.reverse()
   if t%3==0 and rng.random()<.15:x[i,64]=1
   x[i,65]=len(row);x[i,:len(row)]=row
  order=r.permutation(n) if t%4==0 else np.arange(n)
  z=np.array([divmod(int(i),p) for i in order],np.int32)
  if t%17==0:z[-1]=z[0]
  yield perm(x,order),z,p,b
 for d in [1,2,8,12]:
  x=np.zeros((27,66),np.int32);z=np.arange(54,dtype=np.int32).reshape(-1,2)
  for j in range(3):x[j,:d]=(j+1)%3+1;x[j,65]=d
  yield x,z,3,9
 # first and last blocks separated by 63, and internal boundary holes
 for j in range(2):
  z=np.array([(a,k) for a in [0,63] for k in range(3)],np.int32);x=np.zeros((6,66),np.int32)
  for a,row in enumerate([[4,2],[5,1],[1,4],[1,3],[2,3],[1,4]]):
   x[a,:2]=row;x[a,65]=2
  if j:x[3,64]=1
  yield x,z,3,64
def panel():
 src=json.load(open('config/sources.json'))
 rows=[q for db in src for q in json.load(open('config/'+db+'_admit.json')) if q['status']=='keep']
 assert len(rows)==len({q['slot'] for q in rows})
 return rows
if __name__=='__main__':
 if sys.argv[1]=='stress':
  a=[]
  for i,(x,z,p,b) in enumerate(cases()):
   c0=check(i,x,z,p,b,oracle(x));a.append([i,len(x),p,b,*c0])
  np.savetxt("results/stress.csv",a,fmt='%d',delimiter=',',header='test,n,p,B,autoP,autoB,autoVisits,autoEvents,autoPaid,autoKept,tagP,tagB,tagVisits,tagEvents,tagPaid,tagKept,old')
  print(len(a),np.sum(a,axis=0))
 else:
  for item in panel():
   for label,x,z,y in variants(item):check((item['uid'],label),x,z,item['p'],item['B'],y)
  print('verified',len(panel())*4,'graphs')

