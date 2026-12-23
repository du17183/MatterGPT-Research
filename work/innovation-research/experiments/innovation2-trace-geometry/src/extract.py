"""Read signed numerical archives only. No calls to a solver, model or force field."""
from common import *
import pickle,io
class Arrays(pickle.Unpickler):
 def find_class(self,m,n):
  if (m,n) in {('numpy._core.numeric','_frombuffer'),('numpy','dtype'),('numpy._core.multiarray','scalar')}:
   return super().find_class(m,n)
  raise ValueError((m,n))
def dig(x):return sha(np.asarray(x,dtype=np.float64).tobytes())
def tree(a):
 n,paths,edges=a[7:10];P=np.zeros((n,len(a[6])))
 for i in range(1,n):
  path=paths[str(i+1)]
  for b,c in zip(path,path[1:]):
   for v,w,label in edges:
    if {v,w}=={b,c}:P[i,int(label[1:])-1]+=1 if v==b else -1
 return P
def extract(stage):
 pack(stage)
 q=E/{45:'innovation2-b3-reuse-wave45',46:'innovation2-b3-confirmation-wave46'}[stage]
 reg={r.split(maxsplit=1)[1]:r.split()[0]for r in (q/f'W{stage}_SHA256SUMS').read_text().splitlines()}
 def verify(name):
  x=(q/name).read_bytes();assert sha(x)==reg[name],name;return x
 rows=[];catalog=[];npack={}
 for r,st in zip(read(A/f'W{stage}_manifest.csv'),load(A/f'W{stage}_input.json'),strict=True):
  i=r['id'];s=Structure.from_dict(st['structure']);assert i==st['id']
  pk=f'raw/admission/{i}/input.pkl'
  x0,o=Arrays(io.BytesIO(verify(pk))).load();a=o['args'];P=tree(a);n=a[7];group=np.array({1:[0,0,0],21:[0,1,1],22:[0,1,0],23:[0,0,1],3:[0,1,2]}[a[19]])
  assert list(map(str,s.species))==list(a[16]) and len(s)==n,(i,s.species,a[16])
  k=max(group)+1; assert len(x0)==k+3*(n-1)
  replicas=[]
  for endpoint in r['native_replicates'].split('|'):
   path=endpoint.split('/structures/')[0]+'/'
   tr,op,rc=[path+p for p in ('trace0.npz','optimizer.json','receipt.json')]
   rec=json.loads(verify(rc));steps,=json.loads(verify(op));m,=rec['stage2']
   assert rec['id']==i and rec['arm']=='A3' and rec.get('protocol','native')=='native' and m['same_seal']
   assert rec['result']['geometry_endpoint'] and rec['result']['diagnostics']['relax_ran']
   assert all(m['signature']['geometry'][key]==dig(v) for key,v in dict(U=a[6],c0=a[5],M=a[20],L=a[15],P=P).items()),i
   with np.load(io.BytesIO(verify(tr)),allow_pickle=False)as t:
    X,G,F,e,ge,ff=[t[key]for key in ('x','g','f','x_end','g_end','objectives')]
   assert dig(x0)==m['signature']['x0'] and np.array_equal(np.clip(x0,*np.array(o['bounds']).T),X[0]) and dig(e)==m['x_end'] and dig(ge)==m['final_grad'],(i,np.max(abs(x0-X[0])),dig(e)==m['x_end'],dig(ge)==m['final_grad'],dig(x0)==m['signature']['x0'])
   assert np.array_equal(ff.reshape(len(X),-1)[:,0],F) and len(ff)==m['physical']
   assert np.isfinite(X).all()and np.isfinite(G).all()and np.isfinite(F).all()
   ac=[0];j=-1
   for u in steps:
    if u[0][0]==3:
     j+=1;assert dig(X[j])==u[1]
    elif u[0][0]==1:
     assert dig(X[j])==u[1] and dig(G[j])==u[3] and F[j]==u[2]
     ac.append(j)
   assert len(ac)-1==m['nit'] and j+1==len(X)==m['fg'] and np.array_equal(X[ac[-1]],e),(i,m['task'],ac[-1],len(X))
   sig=tuple(dig(z)for z in (X,G,F,e,ge,ff,ac))+(reg[op],)
   replicas.append(sig)
   catalog.append(dict(wave=stage,id=i,rep=rec['rep'],file=path,trace=reg[tr],states=reg[op],receipt=reg[rc],context=reg[pk],native=reg[endpoint],numerics=sha(repr(sig).encode())))
  assert len(set(replicas))==1,i
  # Match the SLICES chart. The lattice uses tied squared row lengths and fixed angles.
  H=P@a[6];f0=H[:,:len(a[5])]@a[5];fo=f0+(H[:,len(a[5]):]@X[:,k:].reshape(len(X),n-1,3))
  d=np.sqrt(np.diag(a[20]));corr=a[20]/np.outer(d,d)
  lengths=np.sqrt(X[:,group]);L=lengths[:,:,None]*np.linalg.cholesky(corr)
  assert np.max(abs(np.diag(a[20])-x0[group]))<1e-7
  assert np.allclose(L@np.transpose(L,(0,2,1)),lengths[:,:,None]*lengths[:,None,:]*corr)
  ii=ac[-1]; delta=s.frac_coords-fo[ii];delta-=delta[0].copy();delta-=np.rint(delta);delta-=delta.mean(0)
  post=float(np.sqrt(np.mean(np.sum((delta@s.lattice.matrix)**2,axis=1))))
  rows.append(dict(wave=stage,id=i,seed=r['seed'],band=st['band'],system=r['system'],n=n,k=k,projected=int(not np.array_equal(x0,X[0])),fg=len(F),nit=m['nit'],discarded=len(X)-len(ac),term=m['task'],converged=int(rec['result']['diagnostics']['relax_converged']),post_rms=post,cell_difference=np.linalg.norm((s.lattice.matrix-L[ii])@np.linalg.inv(L[ii])),same=3))
  for name,arr in dict(X=X,G=G,F=F,ids=ac,L=L,frac=fo).items():npack[i+'_'+name]=np.asarray(arr)
 emit(A/f'W{stage}_audit.csv',rows);emit(A/f'W{stage}_sources.csv',catalog)
 np.savez_compressed(A/f'W{stage}_trace.npz',**npack)
 print(stage,len(rows),collections.Counter(r['term'] for r in rows),collections.Counter(r['converged'] for r in rows),sum(r['fg']for r in rows),sum(r['nit']for r in rows),sum(r['discarded']for r in rows),max(r['post_rms'] for r in rows),flush=True)
if __name__=='__main__':
 cpu()
 for j in [45,46]:extract(j)
