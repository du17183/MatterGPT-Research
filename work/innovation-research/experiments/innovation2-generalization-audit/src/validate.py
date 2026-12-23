"""Read-only audit. Runs on extracted results, no parent experiment data needed."""
from common import *
from itertools import product
from scipy.optimize import linear_sum_assignment
import predict as p,acquire as ac
def verify():
 for manifest in sorted(C.glob('*.sha256')):
  for line in manifest.read_text().splitlines():
   dg,f=line.split();assert sha((B/f).read_bytes())==dg,(manifest,f)
 print('all frozen manifests verified')
 rng=np.random.default_rng(171217)
 for _ in range(250):
  h=int(rng.integers(2,5));n=int(rng.integers(1,7))
  w=tuple(map(int,rng.integers(1,5,n)))
  caps=tuple(map(int,rng.multinomial(sum(w),np.ones(h)/h)))
  c=rng.integers(0,50,(n,h)).tolist()
  ref=min(((sum(w[i]*c[i][j] for i,j in enumerate(y)),y) for y in product(range(h),repeat=n)
           if tuple(sum(v for v,e in zip(w,y) if e==j) for j in range(h))==caps),default=None)
  assert p.assign(w,caps,c)==ref
 print('250 exact orbit DP checks against exhaustive search')
 for _ in range(120):
  n,h,l=map(int,[rng.integers(1,6),rng.integers(2,6),rng.integers(2,8)])
  W=rng.random((n,l,h));G=rng.random((n,l))
  def val(ch):
   if not ch:return 0
   tot=0
   for u in W:
    cost=u[ch];ii,jj=linear_sum_assignment(cost,maximize=True)
    tot+=cost[ii,jj].sum()
   return tot/h
  seq=ac.block(G,W,'Match');used=[]
  for gain,s in seq:
   cur=val(used);peak=max(val(used+[j]) for j in range(l) if j not in used)
   used.append(s)
   assert abs(val(used)-peak)<1e-9 and abs(cur+gain-peak)<1e-9
  assert abs(val(used)-val(list(range(l))))<1e-9
 print('120 matching-greedy instances against independent assignment solver')
 catalog=get(D/'catalog.json');templates=get(D/'templates.json');ext=get(D/'external_queries.json');qs=get(D/'queries.json')
 assert all(set(z)=={'formula','id'} for z in catalog+ext+qs)
 systems=lambda data:{tuple(sorted(z['formula'])) for z in data}
 assert len(systems(ext))==len(ext)==512 and not systems(ext)&systems(catalog+qs)
 assert len(set(tuple(sorted(z['formula'].items())) for z in catalog+qs))==4256
 assert [z['id'] for z in catalog]==[z['id'] for z in templates]
 assert all(z['formula']==reduced(z['symbols']) for z in templates)
 lookup={x['id']:p.source_info(x) for x in templates}
 refs=get(R/'acquired.json')
 assert all(len(v)==len(set(v))==(4000 if m=='All' else 1000) for m,v in refs.items())
 assert refs['All']==list(lookup)
 for a,b,c,d,n in [('proposals','matches',qs,'match',24576),('external_shortlist','external_matches',ext,'hit',43008),('transfer_shortlist','transfer_matches',ext,'hit',122880)]:
  form={str(z['id']):z['formula'] for z in c}
  look={(str(z['id']),str(z.get('size',''))):z['arms'] for z in get(R/(a+'.json'))}
  rows=read(R/(b+'.csv'))
  assert len(rows)==n
  keys=set();ref={k:set(v) for k,v in refs.items()};ref['First']=set(refs['All'][:1000])
  for r in rows:
   t=r['target'];v=r.get('size','');m=r['arm'];k=int(r['rank'])
   assert (t,v,m,k) not in keys and 1<=k<=6
   keys.add((t,v,m,k))
   plans=look[t,v][m];assert len(plans)<=6
   assert int(r[d])==int(r['forward'])*int(r['reverse'])
   if k>len(plans):
    assert r['status']=='EMPTY' and not r['key'] and r[d]=='0'
    continue
   o=plans[k-1];i=o['donor'];assert i==int(r['donor'])
   scope=('All' if v=='4000' else 'First') if v else m.split('_')[0]
   assert i in ref[scope]
   labels=[o['labels'][j] for j in lookup[i][4]]
   assert reduced(labels)==form[t] and r['key']==sha(json.dumps([int(t) if v else t,i,labels]).encode())
  assert len(look)*len(next(iter(look.values())))*6==len(keys)
  print(a,n,'slots checked for membership, output formulas, bidirectional statuses and identities')
 assert all(x['top6']=='0' or int(x['sent'])>=1 for x in read(R/'per_formula.csv'))
 print('PASS')
if __name__=='__main__':verify()
