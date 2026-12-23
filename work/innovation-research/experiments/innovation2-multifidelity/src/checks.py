from family import *
def validate():
 check('screen.sha256')
 assert not (A/'fresh_labels.csv').exists()
 # membership and data provenance
 prev={s:read(A/(s+'.csv')) for s in ['reference','dev','confirm','test','unused','fresh']}
 for f in ['id','system','formula']:
  u=[r[f] for rows in prev.values() for r in rows]
  assert len(u)==len(set(u))
 for line in (C/'previous_manifest.txt').read_text().splitlines():
  h,n=line.split(maxsplit=1);p=Path(n)
  if n.lstrip('./')=='results/models.npz':assert h==sha((C/'previous_models.npz').read_bytes())
  if p.name.startswith(('reference','dev','confirm','test')) and (A/p.name).exists():assert sha((A/p.name).read_bytes())==h
 m=prev['fresh']
 assert np.array_equal(np.stack([feature(r)[1]for r in m]),inp('fresh',False))
 assert sum(int(r['novel']) for r in m)==648
 for i,r in enumerate(m):
  assert int(r['pool'])==i//6 and int(r['slot'])==i%6 and int(r['novel'])==(i<648)
 # Check analytic integrals vs direct support distances at synthetic y, no test responses needed.
 stat=[]
 for s in spec['seeds']:
  q=np.load(R/f'extra_{s}.npz');z=np.load(R/f'prob_{s}.npz')
  c=q['lambda'];g=q['oof'][0,4]
  assert np.all((0<=c)&(c<=1)) and 0<=g<=1
  assert np.allclose(z['local'],(1-c[:,None])*z['direct']+c[:,None]*z['shift'])
  T,S,W=(q[k][:7]for k in ['T','S','W']);y=np.arange(7)*.375
  a,b,d=terms(T,S,W,y);errors=[]
  for j,v in enumerate([0.,.23,.5,1.]):
   for i in range(len(W)):
    f=np.r_[T[i],S[i]];p=np.r_[W[i]*(1-v),W[i]*v]
    brute=p@abs(f-y[i])-.5*p@abs(f[:,None]-f[None,:])@p
    errors.append(abs(brute-(a[i]*v*v-2*v*b[i]+d[i])))
  assert max(errors)<1e-9
  stat.append(dict(seed=s,lambda_global=g,lambda_mean=c.mean(),lambda_median=np.median(c),lambda_min=c.min(),lambda_max=c.max(),zeros=int((c==0).sum()),ones=int((c==1).sum()),err=max(errors)))
 # Commitments include all comparison methods and all single-seed predictions.
 acts=read(R/'actions.csv')
 names=list(dict.fromkeys(row['method']for row in acts))
 def val(r):
  b,i,j=[int(r[x])for x in ('block','pool','request')];slots=list(map(int,r['slots'].split()))
  assert len(set(slots))==len(slots)==3 and min(slots)>=0 and max(slots)<6 and float(r['target'])==centers[j]
  assert r['ids'].split()==[m[b*36+i*6+t]['id']for t in slots]
 for r in acts:val(r)
 for name in names:
  rr=[r for r in acts if r['method']==name]
  assert len(set(i for r in rr for i in r['ids'].split()))==720
  assert [int(r['block'])*6+int(r['pool']) for r in rr]==list(range(240))
  assert sorted(int(r['block'])*6+int(r['request']) for r in rr)==list(range(240))
 print('Checked',len(names),'arms, no overlap, no fresh response table, CRPS distance identity and slot budgets.')
 emit(R/'tests.csv',stat)
if __name__=='__main__':validate()
