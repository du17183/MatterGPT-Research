from pathlib import Path
import pandas as pd, numpy as np, sys, json
out=Path(sys.argv[1] if len(sys.argv)>1 else 'results');out.mkdir(exist_ok=True)
a=pd.read_csv('raw/times.csv');x=pd.read_csv('raw/verify.csv')
dbs=json.load(open('config/sources.json'));full=[]
for db in dbs:full+=json.load(open(f'config/{db}_admit.json'))
s=pd.DataFrame(full).drop(columns='tags');s.to_csv(out/'admission.csv',index=False)
s=s[s.status=='keep']
assert s.slot.nunique()==len(s) and set(x.uid)==set(s.uid) and x.groupby('uid').size().eq(4).all()
K=['uid','layout'];names=K+['arm']
assert not x.duplicated(K).any() and len(a)==len(x)*63 and not a.duplicated(names+['r']).any()
assert a.groupby(names).size().eq(7).all() and a.groupby(K+['r']).pos.nunique().eq(9).all()
assert (a.elapsed>=a.prep).all() and a.rep.between(1,72).all()
assert x.query('layout=="block"').set_index('uid').target.sort_index().equals(s.set_index('uid').native.sort_index())
assert x.query('autoP>0').eval('classes==autoKept').all() and x.query('tagP>0').eval('classes==tagKept').all()
a['ms']=a.elapsed/a.rep*1e-6;a['start']=a.prep/a.rep*1e-6
z=a.groupby(names)[['ms','start']].median().reset_index()
d=x.set_index(K).join(z.pivot(index=K,columns='arm',values='ms'))
d.to_csv(out/'graphs.csv')
rr=a.pivot(index=K+['r'],columns='arm',values='ms')
arms=['KeyJoin','MS2','Cache2','Cache3','Lift27','Auto','AutoLocal','Tag','TagLocal']
ext=arms[:5];batch=arms[1:4];rng=np.random.default_rng(762348)
prep=z.pivot(index=K,columns='arm',values='start')
totals=[];effects=[];work=[];rounds=[];nuisance=[]
def report(db,group,h):
 if h.empty:return
 size=h.groupby(['id','band'])[arms].sum().sort_index()
 ids=size.index.get_level_values(0);bands=size.index.get_level_values(1)
 cols=['db','group','n','clusters','roots']
 label=dict(zip(cols,[db,group,len(h),len(size),int(h.n.sum())]))
 w=label.copy()
 w.update(old=h.old.sum(),noMissing=(h.missing==0).sum(),cut=(h.cut>0).sum(),classes=h.classes.sum())
 for stem in ['auto','tag']:
  keep=h[h[stem+'P']>0]
  w[stem]=len(keep)
  for field in ['Visits','Events','Paid','Kept']:w[stem+field]=keep[stem+field].sum()
 work.append(w)
 parts=prep.loc[h.index].sum()
 for name in arms:
  totals.append(label|dict(arm=name,ms=h[name].sum(),prep=parts[name]))
 ts=rr.loc[rr.index.droplevel(2).isin(h.index)].groupby('r')[arms].sum()
 strata=[np.where(bands==b)[0] for b in sorted(set(bands))]
 picks=np.hstack([rng.choice(g,size=(10000,len(g))) for g in strata])
 draws=size.to_numpy()[picks].sum(axis=1)
 for m in ['Auto','Tag']:
  local=m+'Local'
  alts={'external':ext,'batch':batch,'local':[local],'key':['KeyJoin'],'all':ext+[local],'oracle':ext+[local],'old':['Lift27']}
  if m=='Tag':alts['vsAuto']=['Auto']
  for kind,opts in alts.items():
   best=h[opts].sum().idxmin()
   v=h[m];base=h[best]
   if kind=='oracle':
    best='per_input';base=h[opts].min(axis=1)
    denom=base.groupby(h.id).sum().reindex(ids).to_numpy()[picks].sum(axis=1)
   else:denom=draws[:,[arms.index(o) for o in opts]].min(axis=1)
   low,high=np.quantile(1-draws[:,arms.index(m)]/denom,[.025,.975])
   pg=1-v.sum()/base.sum()
   delta=1-ts[m]/ts[opts].min(axis=1)
   if kind!='oracle' and group=='all':
    for r,y in delta.items():rounds.append(dict(db=db,m=m,against=kind,r=r,gain=y))
   if kind!='oracle' and group=='all' and kind in ['external','local','all']:
    for name,row in size.iterrows():
     rest=size.sum()-row
     nuisance.append(dict(db=db,m=m,against=kind,leaveout=name[0],gain=1-rest[m]/rest[opts].min()))
   effects.append(label|dict(method=m,against=kind,ref=best,new_ms=v.sum(),ref_ms=base.sum(),gain=pg,low=low,high=high,win_inputs=int((v<base).sum()),win_crystals=int(((base-v).groupby(h.id).sum()>0).sum()),win_rounds=(delta>0).sum() if kind!='oracle' else np.nan))
for db,h in d.groupby('db'):
 report(db,'all',h)
 for j in ['layout','B','band']:
  for k,t in h.groupby(j):report(db,str(k),t)
 for key in ['auto','tag']:
  for enabled,data in h.groupby(h[key+'P']>0):report(db,key+str(enabled),data)
 for (b,num),v in h.groupby(['B','layout']):report(db,str(b)+'_'+num,v)
 for f,c in h.groupby(h.missing>0):report(db,'gap'+str(f),c)
for name,l in [('effects',effects),('totals',totals),('work',work),('rounds',rounds),('sensitivity',nuisance)]:
 pd.DataFrame(l).to_csv(out/(name+'.csv'),index=False)
print(pd.DataFrame(work).query('group=="all"').to_string(index=False))
print(pd.DataFrame(effects).query('group=="all"').round(5).to_string(index=False))
print(pd.DataFrame(totals).query('group=="all"').round(4).to_string(index=False))

