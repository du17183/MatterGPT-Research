from common import *
def numbers(x):
 for r in x:
  for k in list(r):
   if k in ('draws','composition','ids','raw_us','target','pool_seed'):continue
   if r[k]=='':r[k]=None
   else:
    try:r[k]=float(r[k])
    except ValueError:pass
 return x
sel=numbers(csvs(R/'selection.csv'));oracle=numbers(csvs(R/'oracle.csv'))
mets=metrics+['minimum','cluster_coverage','e3_coverage','q','angle_geometry','unique_conditional_geometry']
def group(z,fields):
 g=defaultdict(list)
 for x in z:g[tuple(x[k] for k in fields)].append(x)
 return g
def avg(z,g):return mean(x[g] for x in z)
def summarize(z):
 j=[avg(v,'joint') for v in group(z,['target']).values()]
 return dict(pools=len(z),slots=3*len(z),**{k:avg(z,k) for k in mets},**{k+'_n':sum(r[k]!=None for r in z) for k in mets},**{k+'_count':round(sum(r[k]*3 for r in z)) for k in quality+['unique_ratio']},worst_joint=min(j),targets_zero=sum(e==0 for e in j),p10_joint=float(np.quantile(j,.1)),us_p50=statistics.median(x['us'] for x in z),us_p95=float(np.quantile([x['us'] for x in z],.95)),front_Q=sum(x['front_F_q'] for x in z),front_hit=sum(x['front_F_joint'] for x in z))
for add,name in [([], 'summary'),(['seed'],'seeds'),(['stratum'],'strata'),(['target','composition'],'targets')]:
 f=['cohort','decode','method']+add
 emit(R/(name+'.csv'),[dict(zip(f,k))|summarize(z) for k,z in group(sel,f).items()])
res=[];checks=[];reference=[];cost=[]
for (co,de),z in group(sel,['cohort','decode']).items():
 refs={(x['contrast'],x['metric']):x for x in csvs(D/co/'effects.csv') if x.get('stratum','all')=='all'}
 ab=group(z,['method']);ts=sorted({x['target'] for x in z});n=len(ts)
 rng=np.random.default_rng(1152026);boot=rng.multinomial(n,np.repeat(1/n,n),size=20000).astype(float);signs=2*rng.integers(0,2,size=(20000,n))-1
 def vector(m):
  a=sorted(ab[m,],key=lambda x:(x['target'],x['seed']))
  assert [(x['target'],x['seed']) for x in a]==[(t,s) for t in ts for s in plan['seeds']]
  return np.array([[x[k] for k in mets] for x in a],float).reshape(n,3,-1)
 for b in ['A1','A2','A4E']:
  x=vector(b)
  for m, in ab:
   if m==b:continue
   y=vector(m);low={};info=dict(cohort=co,decode=de,method=m,base=b)
   for i,k in enumerate(mets):
    a,c=x[:,:,i],y[:,:,i]
    if not np.isfinite(a).all() or not np.isfinite(c).all():continue
    u=a.mean(1);v=c.mean(1)
    diff=v-u;dv=boot@diff/n;val=float(diff.mean());q=np.quantile(dv,[.025,.975,.05/8])
    low[k]=q[2]
    by=(c-a).mean(0);delta=c-a
    p=(1+np.count_nonzero(np.abs(signs@diff/n)>=abs(val)-1e-14))/20001
    e=info|dict(metric=k,delta=val,rel=val/u.mean() if u.mean()>0 else None,lo=q[0],hi=q[1],sim_lcb=q[2],seed1=by[0],seed2=by[1],seed3=by[2],p=p,
                better=int((delta>1e-12).sum()),worse=int((delta< -1e-12).sum()),target_better=int((diff>1e-12).sum()),target_worse=int((diff< -1e-12).sum()))
    if b=='A1' and m=='A2' and k in metrics:
     ref=refs['D−C' if de=='C2' else 'B−A',k]
     np.testing.assert_allclose([val,*q,*by,p],[float(ref['delta']),*json.loads(ref['ci95']),float(ref['simultaneous_lcb_8']),*json.loads(ref['by_seed']),float(ref['p'])],rtol=0,atol=1e-11)
     reference.append(e|dict(original_holm=ref['holm_p']))
    res.append(e)
   checks.append(info|{k:low[k] for k in quality}|dict(guard=all(low[k]>=-.02 for k in quality),quantity_ok=y[:,:,5].sum()+1e-10>=x[:,:,5].sum()))
 conf=[a for a in z if a['method']=='A2']
 for (g,),o in group([r for r in oracle if r['cohort']==co and r['decode']==de],['group']).items():
  cost.append(dict(cohort=co,decode=de,group=g,combinations=int(sum(u['count'] for u in o)),only_one=sum(u['count']==1 for u in o),pools=len(o),relative=avg(o,'geometry')/avg(conf,'geometry')-1,
    **{f:avg(o,f) for y in ['geometry','minimum','cluster_coverage','e3_coverage'] for f in [y,y+'_gain']},
    **{y+'_improvable':sum((u[y+'_gain'] or 0)>1e-12 for u in o) for y in ['geometry','minimum','cluster_coverage','e3_coverage']}))
for name,z in [('effects',res),('guards',checks),('historical_effects',reference),('ceilings',cost)]:emit(R/(name+'.csv'),z)
assert len(reference)==24
print('Verified',len(reference),'historical effects & bounds')
