"""Generate all hypotheses from frozen historical solver records and endpoint ONLY."""
from common import *
def norm(v):return np.linalg.norm(v,axis=-1)
def per(v):return v/max(float(norm(v)),1.e-12)
def centre(v):return v-v.mean(axis=-2,keepdims=True)
def make(s,X,G,F,ids,L,frac):
 n=len(s); e=ids[-1];lm=s.lattice.matrix;nm=.30*np.sqrt(n)
 lens=np.linalg.norm(L,axis=2)
 def vec(dl,df):
  return np.concatenate((dl/.1,(centre(df)@lm/nm).reshape((*dl.shape[:-1],n*3))),axis=-1)
 Y=vec(np.log(lens/lens[0]),frac-frac[0])
 T=Y[ids];net=T[-1];D=np.diff(T,axis=0);J=per(net)
 d=s.frac_coords-frac[e];d-=d[0].copy();d-=np.rint(d)
 relax=vec(np.log(np.array(s.lattice.abc)/lens[e]),d)
 iso=net*0;iso[:3]=1;zero=iso*0
 C0=dict(iso=iso,net=net,first=D[0] if len(D) else zero,relax=relax)
 dev=T-np.outer(T@J,J)
 if len(T)>2:
  u,b,v=np.linalg.svd(dev,full_matrices=False)
  sv=[v[j]*b[j]*np.sign(v[j]@dev[np.argmax(abs(dev@v[j]))]) for j in [0,1]]
 else:sv=[zero,zero]
 other=np.setdiff1d(np.arange(len(Y)),ids);reject=zero
 if len(other):
  dx=Y[other]-T[np.searchsorted(ids,other)-1]
  dx-=np.outer(dx@J,J);reject=dx[norm(dx).argmax()]
 work=np.maximum(0,-np.diff(F[ids]))
 a=work/(work.sum()+1e-14)
 tangent=a@(D/np.maximum(norm(D)[:,None],1e-12))
 H=dict(tail=D[-1] if len(D) else zero,late=net-T[int((len(T)-1)*.75)],bend=dev[norm(dev).argmax()],pc1=sv[0],pc2=sv[1],work=tangent,reject=reject)
 # f0/f_end and endpoint norms available with no intermediate records.
 fe=lambda f:float(np.log1p(abs(f)))
 b=dict(n=np.log(n),volume=np.log(s.volume/n),condition=np.log(np.linalg.cond(lm)),init=fe(F[0]/n),end=fe(F[e]/n),
        g0=fe(norm(G[0])),ge=fe(norm(G[e])),net_c=norm(net[:3]),net_p=norm(net[3:]),rel_c=norm(relax[:3]),rel_p=norm(relax[3:]),opposition=per(relax)@per(net))
 path=norm(D).sum()
 h=dict(steps=np.log1p(len(D)),discarded=len(other)/len(X),travel=np.log1p(path),straight=norm(net)/(1.e-9+path),
        bend=norm(dev).max()/(1.e-9+path),late=norm(H['late'])/(1.e-9+path),rejection=np.log1p(norm(reject)),concentration=a@a,
        gradient_peak=fe(norm(G).max()),opposition=per(H['late'])@per(relax),swing=per(H['late'])@J,disagree=per(H['bend'])@per(relax))
 feats={**{'e_'+k:float(v)for k,v in b.items()},**{'h_'+k:float(v)for k,v in h.items()}}
 out={'base':np.vstack([lm,s.frac_coords])}
 for ix,tag in enumerate(ids):
  name='init' if not ix else 'end' if ix==len(ids)-1 else 'iter_%04d'%ix
  out[name]=np.vstack((L[tag],frac[tag]))
 if len(ids)==1:out['end']=out['init']
 for k,v in (C0|H).items():
  for mode in (['cell'] if k=='iso' else ['both','cell','atom']):
   r=v.copy()
   if mode=='cell':r[3:]=0
   if mode=='atom':r[:3]=0
   amplitude=max(abs(r[:3]).max(),norm(r[3:]))
   r=r/amplitude if amplitude>=1.e-5 else zero
   for t in loadsteps:
    for sign in (1,-1):
     v0=sign*t*r
     M=lm*np.exp(.1*v0[:3])[:,None]
     df=v0[3:].reshape(n,3)@np.linalg.inv(lm)*nm
     out[f'{k}.{mode}.{sign*t:+.3f}']=np.vstack([M,s.frac_coords+df])
 return out,feats
if __name__=='__main__':
 cpu(); check('locked.sha256');loadsteps=load(C/'screen.json')['steps']
 for j in (45,46):
  te=np.load(A/f'W{j}_trace.npz',allow_pickle=False)
  data={};keys={};feats=[]
  for row in load(A/f'W{j}_input.json'):
   i=row['id'];s=Structure.from_dict(row['structure'])
   out,z=make(s,*(te[i+'_'+k]for k in ('X','G','F','ids','L','frac')))
   data[i]=np.stack(list(out.values()));keys[i]=list(out);assert np.isfinite(data[i]).all()
   feats.append(dict(id=i,**z))
  emit(A/f'W{j}_features.csv',feats);save(A/f'W{j}_actions.json',keys)
  np.savez_compressed(A/f'W{j}_options.npz',**data)
  print(j,len(keys),sum(map(len,keys.values())),len(z))
