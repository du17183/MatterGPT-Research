"""Replay the sealed planning and historical receipt comparisons without touching the older directory."""
from metrics import *
def write(f,rows):
 with (A/f).open("w") as g:
  w=csv.DictWriter(g,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
import collections
V=E/'innovation2-i11-factorial'
def replans():
 prior=read(E/'innovation2-batch01/raw/timing_summary.json')
 obs=list(csv.DictReader((E/'innovation2-batch01/raw/timing.csv').open()))
 h=read(E/'innovation2-batch02/config/import-costs.json')
 startup=st.median(float(r['selector'])-float(r['first_native'])-2 for r in obs)
 overlap=sum(q[1] for q in h['overlap'])/1.e6
 D=[]
 for x in range(2):
  cost=max(0.,startup-x*overlap)+x*h['fork_seconds']
  finish=max(prior['first_native']+2,x*prior['shared'])+cost
  D.append(dict(x=x,startup=startup,overlap=overlap,fork=h['fork_seconds'],cost=cost,finish=finish,score=max(finish,prior['last_B3'])+.1*cost))
 C={};folder=E/'innovation2-i11-rescue'
 menu=read(folder/'config/menu.json')
 policy=read(B/'config/policy.json')
 for s,r in menu.items():
  values=[]
  for j,a in r.items():
   if not j.isdigit():continue
   rs=[read(folder/f'raw/profile-{s}-test{j}-{i}.json') for i in range(3)]
   assert all(len(u['events'])>=len(a) for u in rs)
   costs=[u['cold'] for u in rs]
   values.append(dict(mask=j,t=costs,median=st.median(costs),size=len(a),loaded=rs[0]['loaded']))
  limit=min(u['median'] for u in values)+.060
  best=min((u for u in values if u['median']<=limit),key=lambda u:(u['size'],u['median'],u['mask']))
  assert values==policy[s]['scores'] and policy[s]['mask']==best['mask']
  assert policy[s]['auto']==r[best['mask']] and policy[s]['ordinary']==r['ordinary']
  C[s]=dict(mask=best['mask'],median=best['median'],limit=limit,calls=len(values)*3,action_count=best['size'])
 print('D scores',*[round(q['score'],5) for q in D],'C',[(s,r['mask']) for s,r in C.items()])
 save(A/'plans.json',dict(hist=prior,rows=len(obs),choices=D,C=C))
 return D
def path(p,z):
 start=read(p/'runtime.json')['start']
 rg=p/'resident_workers/shared'
 ready=rg/'shared-d4.json'
 if not ready.exists():ready=next(p.glob('selector_resident/bootstrap-*/warm.json'))
 ready=read(ready)['end']-start
 rows=[];slots=[];skipped=0
 for d in sorted(p.glob('pool_*')):
  v=read(d/'evaluation_runtime.json')
  b3=max(read(f)['end'] for f in d.glob('draw-*.runtime.json'))-start
  slots.append(b3)
  if v['status']=='NO_RECONSTRUCTED_CIF':
   skipped+=1;continue
  assert v['status']=='DELIVERED'
  result=read(d/'pipeline_result.json')['pools'][0]
  proxies=[v[k]['last_proxy_finished']-start for k in ('p0','alignn')]
  q=max(v[k]['end'] for k in ('p0','alignn'))-start
  rows.append(dict(run=p.name,pool=d.name,b=b3,p0=proxies[0],al=proxies[1],ready=ready,q=q,request=v['d4']['start']-start,
      delivered=result['delivered']-start,unique=result['selected_unique'],valid=result['reasonable_cifs'],d4_end=v['d4']['end']-start))
 rows.sort(key=lambda u:u['delivered'])
 prev=0.
 for r in rows:
  L=max(prev,r['b'],r['p0'],r['al'],ready)
  r.update(prev=prev,lower=L,residual=r['delivered']-L,d4_wait=max(ready-r['request'],0.))
  assert r['request']>=max(prev,r['b'],r['p0'],r['al'],r['q'])-1e-6 and r['residual']>=-1e-6 and r['d4_end']>=r['delivered'],r
  prev=r['delivered']
 assert prev==z['seconds'] and z['valid']==sum(r['valid'] for r in rows) and z['unique']==sum(r['unique'] for r in rows)
 assert z['rate']==60*z['unique']/prev and ready==z['d4_ready']
 last={k:max(u[k] for u in rows) for k in ('b','p0','al','ready')}
 bound=max(last.values());leader=max(last,key=last.get)
 return rows,dict(run=p.name,T=prev,skipped=skipped,**last,b_all=max(slots),tail_after_b=prev-last['b'],d4_wait=sum(r['d4_wait'] for r in rows),last_bound=leader,
  bound=bound,rest=prev-bound,first_ask=rows[0]['request'],last_delivered=rows[-1]['pool'],last_b=max(rows,key=lambda u:u['b'])['pool'])
def history():
 D=replans()
 blocks=read(V/'raw/blocks.json')
 a=[];paths=[];scores=[]
 for key,arms in blocks.items():
  bl,k=key.split(':')
  for n,z in arms.items():
   p=V/'raw'/f'live-{bl}-{k}-{n}'
   rows,c=path(p,z);paths.extend(rows)
   a.append(dict(block=bl,k=k,arm=n,**c))
   if (p/'resident_workers/dag-plan.json').exists():
    score=read(p/'resident_workers/dag-plan.json')['score']
    assert score=={str(x['x']):x['score'] for x in D}
  if k=='2':continue
  u=arms['auto'];t=u['seconds'];ts=lambda n:arms[n]['seconds']
  for n,z in arms.items():
   if n!='fixed':
    for f in ['signature','p0_hash','alignn_hash','valid','unique','eform','gap','joint']:assert z[f]==u[f]
  score=dict(block=bl,k=k,**{n:ts(n) for n in arms},unique=u['unique'],fixed_unique=arms['fixed']['unique'],
    fixed_pct=100*(u['rate']/arms['fixed']['rate']-1),six_pct=100*(ts('six')/t-1),
    strong_pct=100*(ts('ordinary')/t-1),fixed_guard=all(u[w]>=arms['fixed'][w] for w in ('valid','eform','gap','joint')))
  score['optimistic_best_of_two']=min(t,ts('ordinary'))
  score['DP_interaction_s']=st.mean(ts(h)+ts(i)-ts(j)-ts(l) for h,i,j,l in [('d','p','dp','six'),('dc','pc','auto','c')])
  scores.append(score)
 assert len(a)==132 and len(scores)==12 and all(r['fixed_pct']>10 and r['fixed_guard'] for r in scores)
 total=lambda f:sum(r[f] for r in scores)
 cpu=read(V/'raw/d4-control.json')
 out=dict(runs=len(a),pools=len(paths),D4_cpu={n:st.median(x['elapsed'] for x in cpu if x['mode']==n) for n in ('inherit','fresh')},
  unique=total('unique'),fixed_unique=total('fixed_unique'),fixed_pct=100*(total('unique')*total('fixed')/total('fixed_unique')/total('auto')-1),
  min_fixed=min(t['fixed_pct'] for t in scores),min_six=min(t['six_pct'] for t in scores),six_pct=100*(total('six')/total('auto')-1),
  auto=total('auto'),ordinary=total('ordinary'),ordinary_wins=sum(r['ordinary']<r['auto'] for r in scores),
  best_two=total('optimistic_best_of_two'),hindsight_extra_pct=100*(total('auto')/total('optimistic_best_of_two')-1),
  inter=total('DP_interaction_s')/12)
 print(out);save(A/'history.json',out)
 write('history_scores.csv',scores);write('history_events.csv',paths);write('history_paths.csv',a)
if __name__=='__main__':history()
