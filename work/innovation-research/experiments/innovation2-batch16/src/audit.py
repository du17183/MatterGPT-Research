from common import *
import replay118 as ar
src=D/'P111'
ref={(o['target'],o['seed'],o['method'],o['K']):o for o in read(src/'selections.json') if o['policy']=='default'}
history=[]
for p in read(src/'pools.json'):
 if p['policy']!='default':continue
 for k in [4,6,8]:
  for m in ['D1','D2','D3','D4']:
   t,s=p['target_id'],p['seed']
   idx,trace=take(p['rows'][:k],p['distance'][:k],m,3,s,t,.5)
   j=measure(p,idx,k);v=ref.pop((t,s,m,k))
   assert j['selected_ids']==v['selected_ids'] and all(abs(j[a]-v[a])<1e-12 for a in metrics)
   history.append(dict(target=t,seed=s,K=k,method=m,**{a:j[a] for a in metrics},fallback=sum(z['reason']=='quality-fallback' for z in trace)))
assert not ref and len(history)==5760
emit(R/'p111_replay.csv',history)
out={}
for m in ['D1','D2','D3','D4']:
 z=[r for r in history if r['method']==m and r['K']==8]
 out[m]={a:mean(r[a] for r in z) for a in metrics}|dict(fallback=sum(r['fallback'] for r in z))
save('p111.json',out)
print('P111',out)
audit=[];ab=[];gl=[]
for n in (115,116):
 src=D/f'P{n}'
 led={(x['cell'],x['id']):x for x in csvs(src/'selection_ledger.csv')}
 sel={(x['cell'],x['target'],int(x['seed'])):x for x in csvs(src/'selected_by_target_seed.csv')}
 for p,k in pools(n):
  dec=k['decode'];t=k['target'];s=k['seed'];r=p['rows']
  for x in r:
   if x['score'] is not None:assert abs(math.exp(-x['P0_error']/.35)-x['score'])<1e-13
   assert x['eform_hit']==(x['eform_error'] is not None and x['eform_error']<=.35)
   assert x['gap_hit']==(x['gap_error'] is not None and x['gap_error']<=.50)
   assert x['joint']==(x['eform_hit'] and x['gap_hit'])
   assert (x['e3'] is not None)==x['valid']
  for m,cell in zip(['D2','D4'],'AB' if dec=='C0' else 'CD'):
   idx,why=take(r,p['distance'],m,3,s,t)
   j=measure(p,idx,8);v=sel.pop((cell,t,s))
   assert j['selected_ids']==json.loads(v['selected_ids']) and all(abs(j[a]-float(v[a]))<1e-12 for a in metrics)
   for a,x in enumerate(r):
    o=led.pop((cell,x['id']))
    assert int(o['seed'])==s and int(o['draw'])==a and o['target']==t
    assert (o['eligible']=='True')==eligible(x) and (o['selected']=='True')==(a in idx)
    if a in idx:assert int(o['rank'])==1+idx.index(a) and o['reason']==why[idx.index(a)]['reason']
   audit.append(k|dict(cell=cell,valid_pool=sum(x['valid'] for x in r),eligible_n=sum(eligible(x) for x in r),**{a:j[a] for a in metrics+['angle_geometry','e3_unique']},**{a:int(v[a]) for a in ['fallback','maxmin','quality_anchor']},selected=j['selected_ids']))
  # Original R=3 row generation, unchanged sampling seed (not the training seed).
  c=ar.build_pool(p);orders=[sorted(range(8),key=lambda j:ar.keyed(k['cohort'],t,p['seed'],i,j)) for i in range(ar.CNT)]
  for m in ar.MODES:
   res=[]
   for perm in (orders if m in ['FilterRandom','AnchoredRandom','AllRandomDiagnostic'] else orders[:1]):
    fb=0
    if m in ['D2','D4']:
     a,w=take(r,p['distance'],m,3,p['seed'],t);fb=sum(z['reason']=='quality-fallback' for z in w)
    else:a=ar.take_ablated(r,p['distance'],m,3,perm)
    row=measure(c,a+list(range(8,11-len(a))),8)
    res.append(row|dict(used_fraction=len(a)/3,fallback_rate=fb/3))
   ab.append(k|dict(selector=m,R=3,**{a:mean(z[a] for z in res) for a in metrics+['used_fraction','fallback_rate']}))
 assert not led and not sel
 for cell in 'ABCD':
  z=[x for x in audit if x['cohort']==f'P{n}' and x['cell']==cell]
  a=[x for x in csvs(src/'global_unique_ledger.csv') if x['cell']==cell]
  gl.append(dict(cohort=f'P{n}',cell=cell,pools=len(z),slots=len(z)*3,valid_raw=sum(x['valid_pool'] for x in z),eligible=sum(x['eligible_n'] for x in z),global_e3=len({(x['target'],x['e3_pooled_class']) for x in a}),**{y:sum(x[y] for x in z) for y in ['e3_unique','fallback','maxmin','quality_anchor']},**{y:mean(x[y] for x in z) for y in metrics+['angle_geometry']}))
 print('Replay',n,gl[-1],flush=True)
emit(R/'history_replay.csv',audit);emit(R/'evidence.csv',gl);emit(R/'components.csv',ab)
re=ar.contrasts(ab);emit(R/'p118_replay.csv',re)
key=lambda x:tuple(x[y] for y in ['cohort','decode','component','metric'])
known={key(x):x for x in csvs(D/'P118/ablation_effects.csv')}
for x in re:
 old=known.pop(key(x))
 assert abs(x['delta']-float(old['delta']))<1e-12,(x,old)
assert not known
print('Verified P118',len(re),'component deltas')
