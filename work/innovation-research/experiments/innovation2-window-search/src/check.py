"""Retrospective integrity checks and class overlap, no decisions are optimized here."""
from search import *
import platform,importlib.metadata as meta
def quality():
 check('screen.sha256'); check('dev.sha256');check('allocation.sha256');check('lock.sha256')
 assert not (A/'test_labels.csv').exists()
 groups=[read(A/f'{n}.csv')for n in ('reference','dev','test','unused','confirm')]
 for field in ['id','formula','system']:
  assert len({v[field]for g in groups for v in g})==sum(map(len,groups))
 summary={}
 for part in ('dev','confirm'):
  seq=read(R/(part+'_events.csv'));u=read(R/(part+'_transactions.csv'))
  scores=load(R/(part+'_stats.json'))
  static=read(R/(part+'_static.csv'));n=scores['n'];mats=dict(np.load(R/(part+'_matrix.npz')))
  d=np.stack([mats[t] for t in ('RF','ET','HGB')],axis=1)
  assert np.isfinite(d).all() and np.allclose(d.sum(-1),1)
  # Replay ordinal decisions with the remaining 50% of labels replaced by NaN.
  for k in ['ordinal','order','edge','binary','update']:
   r=[x for x in seq if x['mode']==k]
   for b in range(n):
    hist=r[6*b:6*b+6]
    if k=='ordinal':
     seen=np.full((6,6),np.nan)
     for obs in u:
      if obs['method']==k and int(obs['block'])==b:seen[int(obs['local_pool']),int(obs['local_item'])]=float(obs['mbj'])
     assert np.isfinite(seen).sum()==18
     trace=run(d[b],Desk(seen),k,b)
     assert all(all(str(x[nm])==y[nm]for nm in x)for x,y in zip(trace,hist,strict=True))
    for x in hist:
     assert float(x['static'])<=float(x['recourse'])+2e-9<=float(x['perfect_expert'])+4e-9
  # Compare exact fixed assignment vs unchanged pairing within the very same block.
  g=np.random.default_rng(seed);W=g.multinomial(n,[1/n]*n,size=cfg['resamples']);bk={}
  for key in ('mix','blend'):
   arr=[x for x in static if x['method']==key]
   a=np.array([int(r['hits'])-int(r['same_order'])for r in arr])
   bk[key]=dict(increase=int(a.sum()),ci=np.percentile(W@a,[2.5,97.5]).tolist(),won=int((a>0).sum()),lost=int((a<0).sum()))
  def series(k):
   return [(a['block'],a['pool'],a['target'],sorted(a['ids'].split(','))) for a in seq if a['mode']==k]
  change={}
  for k in ('order','edge','binary','update'):
   change[k]=dict(time_order=sum(a!=b for a,b in zip(series(k),series('ordinal'))),commitment=sum(a!=b for a,b in zip(sorted(series(k)),sorted(series('ordinal')))))
  summary[part]=dict(offline_blocks=n,precommitted=True,equality_unseen_mask=True,changed_vs_ordinal=change,ordinary=bk)
  print(part,summary[part])
 save(R/'verification.json',summary)
if __name__=='__main__':quality()
