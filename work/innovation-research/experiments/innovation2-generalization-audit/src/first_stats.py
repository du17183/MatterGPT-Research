from common import *
cfg=check()
rows=read(R/'matches.csv')
q=get(D/'queries.json')
z={t['id']:t['formula'] for t in q}
grouped=defaultdict(list)
for a in rows:grouped[int(a['target']),int(a['size']),a['arm']].append(a)
out=[];summary=[];pair=[]
for (t,n,m),v in grouped.items():
 assert [int(x['rank']) for x in v]==list(range(1,7))
 out.append(dict(target=t,size=n,method=m,formula=v[0]['formula'],unseen=int(v[0]['system_unseen']),sent=sum(r['status']!='EMPTY' for r in v),
  top1=int(v[0]['match']),top3=max(int(x['match']) for x in v[:3]),top6=max(int(x['match']) for x in v),changed_hit=int(any(int(x['match']) and x['direct']=='0' for x in v)),ordinary_hit=int(any(int(x['match']) and x['direct']=='1' for x in v))))
emit(R/'per_formula.csv',out)
methods=list(cfg['controls'])+list(cfg['experiments'])
for n in [1000,4000]:
 for part in ['all','unseen_system','six_B1','no_B1']:
  block=[a for a in out if a['size']==n]
  tt=sorted(a['target'] for a in block if a['method']=='B1' and (part=='all' or part=='unseen_system' and a['unseen'] or part=='six_B1' and a['sent']==6 or part=='no_B1' and a['sent']==0))
  strata={m:sorted([r for r in block if r['method']==m and r['target'] in tt],key=lambda r:r['target']) for m in methods}
  # Shared target block resamples preserve every approach and avoid treating six proposals as independent.
  boot=np.random.default_rng(cfg['seed']).multinomial(len(tt),np.ones(len(tt))/len(tt),size=cfg['bootstrap'])
  v={}
  for m,j in strata.items():
   assert [t['target'] for t in j]==tt
   v[m]=np.array([x['top6'] for x in j],dtype=float)
   summary.append(dict(size=n,subset=part,method=m,N=len(tt),**{s:sum(e[s] for e in j) for s in ['sent','top1','top3','top6','changed_hit','ordinary_hit']},only_changed=sum(e['changed_hit'] and not e['ordinary_hit'] for e in j)))
  for m in methods:
   for ref in [x for x in methods if x!=m]:
    diff=v[m]-v[ref];lo,hi=np.quantile(boot@diff/len(tt),[.025,.975])
    pair.append(dict(size=n,subset=part,method=m,baseline=ref,n=len(tt),won=int((diff>0).sum()),lost=int((diff<0).sum()),delta_pp=100*diff.mean(),lo_pp=100*lo,hi_pp=100*hi,relative_pct=100*diff.sum()/v[ref].sum() if v[ref].sum()>0 else 'NA'))
emit(R/'first_summary.csv',summary);emit(R/'first_pairs.csv',pair)
print('full-panel effects in pp')
for x in pair:
 if x['subset']=='all' and x['method'] in ['H','U','Hmean'] and x['baseline'] in ['B1','B3ref','U','Hmean']:print(x['size'],x['method'],x['baseline'],x['won'],x['lost'],*[round(x[v],2) for v in ['delta_pp','lo_pp','hi_pp','relative_pct']])
