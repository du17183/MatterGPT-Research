"""Post-test attribution on the same fixed split. No changes to committed scores or release criteria."""
from family import *
from evaluate import ci
from concurrent.futures import ProcessPoolExecutor
def aux(s):
 X=inp('reference');Y=labels('reference');Z=inp('fresh')
 check('sealed.sha256')
 o={}
 for mode in ['eps','missing_only','permuted','base']:
  x=X.copy();z=Z.copy()
  if mode=='base':x=x[:,:-5];z=z[:,:-5]
  if mode=='missing_only':x[:,-5:-1]=0;z[:,-5:-1]=0
  if mode=='permuted':
   rng=np.random.default_rng(s+1101)
   for r in [x,z]:
    m=r[:,-1]==0
    r[m,-5:-1]=rng.permutation(r[m,-5:-1])
  _,t,w=pair(x,Y,z,s)
  v=event(t,w)
  if mode in ('eps','base'):
   orig=np.load(R/f'prob_{s}.npz')['shift' if mode=='eps' else 'shift_base']
   assert np.allclose(v,orig,atol=1.e-12,rtol=0)
  o[mode]=v
 return o
def selected(m,y,ss):
 r=[q for q in ss if q['method']==m]
 h=np.array([[int(a) for a in q['slots'].split()] for q in r]).reshape(-1,6,3)
 j=np.array([int(q['request'])for q in r]).reshape(-1,6)
 return j,h,score(y,j,h)
def diag():
 with ProcessPoolExecutor(3) as ex:out=list(ex.map(aux,spec['seeds']))
 y=labels('fresh');r=read(R/'actions.csv');summary=[]
 p=dict(np.load(R/'prob.npz'))
 for m in out[0]:
  v=np.mean([a[m] for a in out],axis=0)
  k='shift' if m=='eps' else ('shift_base' if m=='base'else m)
  if k in p:assert np.allclose(p[k],v)
  p[k]=v
 pts=dict(np.load(R/'point.npz'))
 modes=['shift','local','shift_base','missing_only','permuted','qdelta','previous_mse','previous_blend']
 d={};q=[];con=[]
 for k in modes:
  if k in ('missing_only','permuted'):
   j,h=action(p[k]);g=score(y,j,h)
  else:j,h,g=selected(k,y,r)
  d[k]=j,h,g
  q.append(dict(method=k,total=int(g.sum()),novel=int(g[:18].sum()),known=int(g[18:].sum()),served=int((g>0).sum())))
 rng=np.random.default_rng(spec['boot_seed'])
 boot=np.c_[rng.integers(0,18,(10000,18)),rng.integers(18,40,(10000,22))]
 rows=read(A/'fresh.csv');v=inp('fresh')
 for left,right in [('local','shift'),('shift','shift_base'),('shift','qdelta'),('shift','previous_blend'),('shift','missing_only'),('missing_only','shift_base'),('shift','permuted')]:
  l,o,g=d[left];k,t,u=d[right];delta=(g-u).sum(1)
  achange=l!=k;schg=(np.sort(o,2)!=np.sort(t,2)).any(2)
  def got(j,h):
   return {(i,b,ii,int(j[i,b])) for i in range(40)for b in range(6)for ii in h[i,b]if abs(y[36*i+6*b+ii]-centers[j[i,b]])<=width}
  a=got(l,o);b=got(k,t)
  summary.append(dict(left=left,right=right,assigned=int(achange.sum()),changed_set=int(schg.sum()),either=int((achange|schg).sum()),gained_pairs=len(a-b),lost_pairs=len(b-a),gained_ids=len({w[:3]for w in a}-{w[:3]for w in b}),lost_ids=len({w[:3]for w in b}-{w[:3]for w in a}),net=int(delta.sum()),ci=ci(delta[boot].sum(1)),wins=int((delta>0).sum()),losses=int((delta<0).sum())))
  for key,group in [('added',a-b),('lost',b-a)]:
   for i,z,ii,t0 in sorted(group):
    n=36*i+6*z+ii;con.append(dict(left=left,right=right,event=key,block=i,pool=z,id=rows[n]['id'],target=centers[t0],eps_missing=int(v[n,-1]),opt=v[n,0],mbj=y[n]))
  if left=='local':
   changed=[]
   for i,z in np.argwhere(achange|schg):
    changed.append(dict(block=i,pool=z,shift_target=centers[k[i,z]],local_target=centers[l[i,z]],shift_hits=u[i,z],local_hits=g[i,z],any_possible_here=int((abs(y.reshape(-1,6,6)[i,z,:,None]-centers)<=.5).any())))
   emit(R/'changed.csv',changed)
 # Holding actions fixed and allowing only one component of the oracle to change.
 j,h,g=d['shift']
 H=(abs(y.reshape(-1,6,1,6)-centers[:,None])<=width).astype(int)
 E0=H.sum(-1).clip(0,3)
 idx=top3(reorder({'p':p['shift']})['p'])[0]
 E1=np.take_along_axis(H,idx,axis=3).sum(-1)
 arrange=lambda edge:edge[:,np.arange(6),perms].sum(-1).max(1)
 def fixed(edge):return edge[np.arange(40)[:,None],np.arange(6),j].sum(1)
 assert (fixed(E1)==g.sum(1)).all()
 # Independent post hoc horizon check of relaxation on averaged forecasts
 from bound import reach
 L,U=[reorder({'p':f(p['direct'],p['shift'])})['p']for f in [np.minimum,np.maximum]]
 box=reach(y,L,U)
 # This family contains the fixed endpoints but not necessarily the ensemble of seed-specific mixtures.
 assert (arrange(E0)==[v0['all']for v0 in box]).all()
 assert (fixed(E1)<=[v0['relaxed']for v0 in box]).all()
 emit(R/'attribution.csv',summary);emit(R/'auxiliary.csv',q);emit(R/'replacement.csv',con)
 peak=dict(current=int(g.sum()),triples_only=int(fixed(E0).sum()),assignment_only=int(arrange(E1).sum()),either=int(arrange(E0).sum()),averaged_endpoints_box_only=sum(x['relaxed']for x in box))
 pred=[]
 for n,mask in [('all',np.ones(len(v),bool)),('gap0',v[:,0]==0),('gapPOS',v[:,0]>0),('eps_missing',v[:,-1]>0),('eps_observed',v[:,-1]==0)]:
  pred.append(dict(group=n,n=int(mask.sum()),positive=int((y[mask]>0).sum()),any=int((abs(y[mask,None]-centers)<=.5).any(1).sum()),**{k:abs(y[mask]-pts[k][mask]).mean() for k in ['opt','qrf_nogap','qrf_base','qdelta','direct','shift','shift_base','local']}))
 emit(R/'subgroups.csv',pred)
 save(R/'posthoc.json',peak);print(q,peak)
if __name__=='__main__':diag()
