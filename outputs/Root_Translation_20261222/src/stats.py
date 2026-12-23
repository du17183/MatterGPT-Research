import pandas as pd, numpy as np, json, hashlib, sys
from pathlib import Path
from itertools import chain
O=Path(sys.argv[1] if len(sys.argv)>1 else 'results');O.mkdir(exist_ok=True)
summary=[];spread=[];byround=[];sizes=[];matrices=[];counts=[]
rng=np.random.default_rng(278504)
def test(tag,h,name,alt,peers):
 i=h.index
 v=h[alt].values
 p=h[list(peers)]
 fixed=p.sum().idxmin()
 ref=p[fixed].values
 if name=='oracle':ref=p.min(axis=1).values
 total=ref.sum()
 base=h[alt].sum()
 if name=='oracle':c=ref[sel].sum(axis=1)
 else:c=draw[:,[h.columns.get_loc(b) for b in peers]].min(axis=1)
 low,hi=np.quantile(1-draw[:,h.columns.get_loc(alt)]/c,[.025,.975])
 m=times[alt];b=times[list(peers)].min(axis=1)
 reb=(1-m/b)
 win=int((reb>0).sum()) if name!='oracle' else None
 leave=total-ref if name=='oracle' else (p.sum()-p).min(axis=1).values
 loo=1-(base-v)/leave
 if name in ['single','all','Local','LocalJoin','LocalKey','Lane','KeyJoin'] and section=='all' and (k,u)==(500,20):
  for rep,x in reb.items():byround.append(dict(panel=tag,arm=alt,ref=name,rep=rep,gain=x))
 spread.append(dict(panel=tag,section=section,K=k,U=u,arm=alt,ref=name,best=fixed if name!='oracle' else 'per_graph',n=len(h),test_ms=base/1000,ref_ms=total/1000,gain=1-base/total,low=low,high=hi,wins=(v<ref).sum(),med_gain=np.median(1-v/ref),rounds=win,loo_min=loo.min(),loo_max=loo.max()))
def read(p):return json.load(open(p))
def verified(d):
 roster=read(d/'config/roster.json');v=pd.DataFrame(read(d/'config/admission.json'))
 assert len(v)==72 and [x['id'] for x in roster]==list(v.id)
 seen=read(d/'config/exclude.json')
 assert not set(seen['ids'])&set(v.id)
 formula={str(x) for x in seen['formula']};assert all(str(x['formula']) not in formula for x in roster) and len(set(str(x['formula']) for x in roster))==72
 for x in v.itertuples():
  if x.status not in ['kept','repeat']:continue
  b=np.fromfile(d/'data/abi'/(x.id+'.bin'),np.int32);n,w,h=b[:3]
  assert x.slot==hashlib.sha256(b[3+n:3+n+n*w].tobytes()).hexdigest()
  y=b[3+n+n*w:].reshape(n,221);assert (y[:,0]==np.arange(1,n+1)).all()
  assert x.native==hashlib.sha256(y[:,1:].tobytes()).hexdigest()
 v=v[v.status=='kept'];assert v.slot.nunique()==len(v)
 return v
first=verified(Path('.'));second=verified(Path('replication'))
assert not set(first.slot)&set(second.slot)
for tag,src,nround in [('dev','raw/dev',7),('confirm','raw/confirm',9),('independent','replication/raw/independent',9),('challenge','raw/challenge',7)]:
 t=pd.read_csv(src+'.csv')
 b=pd.read_csv(src+'_check.csv')
 t['us']=t.ns/t.batch/1000;t['init']=t.prep/t.batch/1000
 assert (t.ns>=t.prep).all()
 if tag=='dev':b['band']='dev';b['fresh']=True
 else:
  z=second if tag=='independent' else first
  b['uid']=b.id.str.split('_').str[0]
  if tag=='challenge':b['type']=b.id.str.split('_').str[-1]
  b=b.merge(z[['id','band','fresh','native']].rename(columns={'id':'uid'}),on='uid',validate='m:1')
  assert set(b.uid)==set(z.id)
  mask=((b.K==500)&(b.U==20))
  if tag=='challenge':mask&=(b.type=='original')
  assert b[mask].sha.eq(b[mask].native).all()
 names=['id','K','U','arm']
 assert not t.duplicated(names+['rep']).any() and t.groupby(names).size().eq(nround).all()
 assert len(t)==len(b)*t.arm.nunique()*nround
 assert not b.duplicated(['id','K','U']).any()
 j=t.groupby(names,as_index=False)[['us','init']].median().merge(b,on=['id','K','U'],validate='m:1')
 matrices.append(j.assign(panel=tag));counts.append([tag,len(t),t.batch.sum()])
 panels=[(tag,b)] if tag!='challenge' else [(tag+'_'+k,a) for k,a in b.groupby('type')]
 for panel,c in panels:
  for (k,u),data in c.groupby(['K','U']):
   sections={'all':data}
   if (k,u)==(500,20) and tag!='dev':
    sections.update(fresh=data[data.fresh],active=data[data.eligible==1],fallback=data[data.eligible==0])
    if tag!='challenge':sections.update({x:q for x,q in data.groupby('band')})
   for section,sub in sections.items():
    if len(sub)<2:continue
    sel0=j[(j.K==k)&(j.U==u)&j.id.isin(sub.id)]
    for arm,v in sel0.groupby('arm'):
     summary.append(dict(panel=panel,section=section,K=k,U=u,arm=arm,n=len(v),total_ms=v.us.sum()/1000,prep_ms=v.init.sum()/1000))
    x=sub[sub.eligible==1]
    sizes.append(dict(panel=panel,section=section,K=k,U=u,n=len(sub),roots=sub.n.sum(),active=len(x),active_roots=x.n.sum(),**x[['shared_events','events','keys','classes','nodes','slots']].sum().to_dict()))
    h=sel0.pivot(index='id',columns='arm',values='us');bands=sub.set_index('id').loc[h.index,'band']
    g=[np.where(bands.values==z)[0] for z in sorted(bands.unique())]
    sel=np.column_stack([rng.choice(s,(20000,len(s))) for s in g])
    draw=h.values[sel].sum(axis=1)
    times=t[(t.K==k)&(t.U==u)&t.id.isin(sub.id)].groupby(['rep','arm']).us.sum().unstack()
    opts=[c for c in h if c!='Lift']
    scalar=[c for c in opts if c in ['KeyJoin','Join','Reverse','Lazy']]
    for label,opt in [('single',scalar),('all',opts),('oracle',opts)]+[(a,[a]) for a in opts]:
     test(panel,h,label,'Lift',opt)
    if tag=='independent':
     for label,opt in [('LocalKey',['LocalKey']),('single',scalar),('Lift',['Lift'])]:
      test(panel,h,label,'LiftKey',opt)
pd.concat(matrices).to_csv(O/'graphs.csv',index=False)
for fname,rows in [('effects',spread),('rounds',byround),('work',sizes),('totals',summary)]:
 pd.DataFrame(rows).to_csv(O/(fname+'.csv'),index=False)
pd.DataFrame(counts,columns=['name','records','sweeps']).to_csv(O/'counts.csv',index=False)
print(pd.DataFrame(spread).query("section=='all' and K==500 and U==20 and panel in ['confirm','independent'] and ref in ['single','all','Join','LocalJoin','LocalKey','oracle','Lane']").round(5).to_string(index=False))
print(pd.DataFrame(sizes).query("section=='all' and K==500 and U==20").to_string(index=False))

