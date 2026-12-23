from assign import *
plan=load(C/'screen.json')
ix=np.arange(6)
# Relative permutation m means the target of base[m[i]] is now paired to i.
def split_cycles(m):
 seen=set();r=[]
 for t in range(len(m)):
  if t in seen:continue
  q=t;u=[]
  while q not in seen:seen.add(q);u.append(q);q=m[q]
  if len(u)>1:
   e=np.arange(len(m));e[u]=m[u];r.append(e)
 return r
parts=[split_cycles(m)for m in perms]
single=np.array([len(c)==1 for c in parts]);assert single.sum()==409
permidx={tuple(k):i for i,k in enumerate(perms)}
def totals(mat):return mat[:,ix,perms].sum(-1)
def correct(b):
 return np.array([assignment(v)for v in b])
def packy(name,D):
 y=labels(name).reshape(-1,6,6)
 h=(cls(y[:,:,None,:],centers[:,None])==1).astype(int)
 assert np.array_equal(h,abs(y[:,:,None,:]-centers[:,None])<=.5)
 idx,base=top3(D['blend'][...,1])
 actual=np.take_along_axis(h,idx,axis=-1).sum(-1)
 return base,actual,h,idx
def verify_archive():
 p={v.split(maxsplit=1)[1]:v.split()[0] for v in (C/'predecessor_manifest.txt').read_text().splitlines()}
 for line in (C/'screen.sha256').read_text().splitlines():
  h,n=line.split(maxsplit=1)
  if n=='config/screen.json':continue
  assert any(p.get('./'+v)==h for v in [n,n.replace('raw/','results/')]),n
 for k in ('system','id','formula'):
  seen=[r[k]for n in ('dev','confirm','reference','test')for r in read(A/(n+'.csv'))]
  assert len(set(seen))==len(seen)
def sensitivity(b):
 S=b[ix,perms].sum(1)
 d=np.sum(perms[:,None,:]!=perms[None,:,:],axis=2)
 radius=((S[None,:]-S[:,None])/(2*np.maximum(d,1))).max(1)
 # Derive equivalent maximal advantage on a single alternating cycle.
 for pi in np.arange(len(perms)):
  p=perms[pi];t=p[perms[single]];alt=b[ix,t].sum(1)
  r=max(0,np.max((alt-S[pi])/(2*(p!=t).sum(1))))
  assert abs(r-radius[pi])<1e-10
 return radius
def bound(split):
 D=dict(np.load(A/(split+'_matrix.npz')))
 base,obs,h,idx=packy(split,D)
 score=totals(base);actual=totals(obs)
 winners=correct(base)
 n=len(winners);v0=obs[np.arange(n)[:,None],ix,winners].sum(1)
 prev=read(A/f'{split}_policies.csv')
 strongest=max(int(v['hits']) for v in prev)
 assert sum(v0)==int(next(r['hits']for r in prev if r['method']=='blend'))
 summary=[];details=[]
 for t in range(n):
  b=base[t];z=obs[t];p=winners[t]
  radius=sensitivity(b)
  local=z[ix,p[perms]].sum(1)-v0[t]
  cancels=ties=opp=0
  for a,cycles in enumerate(parts):
   if len(cycles)<2:continue
   gaps=[local[permidx[tuple(e)]]for e in cycles]
   assert sum(gaps)==local[a]
   if min(gaps)<0<max(gaps):
    opp+=1;cancels+=int(local[a]==0)
   ties+=int(local[a]==0)
  sub=dict(panel=split,block=t,blend=int(v0[t]),fixed_triple=int(actual[t].max()),full=int(totals(np.minimum(h.sum(-1),3))[t].max()),
           best_ties=int((actual[t]==actual[t].max()).sum()),opposite=opp,masked=cancels,multi_ties=ties)
  for e in plan['bounds']:
   ok=radius<=e+1.e-10
   sub['reach'+str(e)]=int(actual[t][ok].max());sub['plans'+str(e)]=int(ok.sum())
  for k,m in enumerate(perms):
   details.append(dict(block=t,pi=''.join(map(str,m)),prior=score[t,k],hits=actual[t,k],min_radius=radius[k],feasible=int(radius[k]<=plan['rho']+1.e-10)))
  summary.append(sub)
 emit(R/(split+'_reachable.csv'),details);emit(R/(split+'_diagnostic.csv'),summary)
 sums={k:sum(r[k]for r in summary)for k in summary[0]if k not in ['block','panel']}
 sums.update(blocks=n,strongest=strongest,need=max(math.ceil(1.05*strongest),strongest+2),
             informative=sum(r['masked']>0 for r in summary),nonunique=sum(r['best_ties']>1 for r in summary))
 sums['passed']=sums['reach0.25']>=sums['need'] and sums['informative']>0
 print(split,sums,flush=True)
 return sums
if __name__=='__main__':
 check('screen.sha256');verify_archive()
 r={t:bound(t)for t in ('dev','confirm')};r['release']=all(v['passed']for v in r.values());save(R/'ceiling.json',r)
