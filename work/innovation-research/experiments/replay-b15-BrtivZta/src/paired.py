"""Paired resampling of whole compositions. Separate whole-block timing resampling."""
from common15 import *
cfg=read(K/'protocol.json')
meta=list(rows(F/'panel.csv'))
p=list(rows(J/'pools.csv'));b=list(rows(J/'blocks.csv'));e=list(rows(J/'e3_changes.csv'))
rng=np.random.default_rng(cfg['rng_bootstrap'])
arms=cfg['arms'];cnt=cfg['resamples']
def pick(x,g):
 if g=='all':return True
 if g.startswith('proxy_'):return x['proxy']=={'proxy_multi':'complex_multi','proxy_repeat':'binary_repeat','proxy_large':'large'}[g]
 return g in (x['group'],x['panel'])
def weights(tags):
 n=len(tags);w=np.zeros((cnt,n))
 for s in sorted(set(tags)):
  ids=np.flatnonzero(np.array(tags)==s);k=len(ids)
  w[:,ids]=rng.multinomial(k,np.ones(k)/k,cnt)
 return np.vstack((np.ones((1,n)),w))
def smartdiv(x,y):
 out=np.full_like(x,np.nan,dtype=float)
 return np.divide(x,y,out=out,where=y>0)
def ci(y):
 z=y[1:][np.isfinite(y[1:])]
 return dict(estimate=y[0],lo=np.quantile(z,.025) if len(z) else None,hi=np.quantile(z,.975) if len(z) else None,defined=len(z))
def matrix(items,field,keys,names):
 ix={x:i for i,x in enumerate(keys)};out=np.zeros((len(keys),len(names)))
 for t in items:
  if t[field] in ix:out[ix[t[field]]]+=[float(t[n]) for n in names]
 return out
paired=[];time=[];mcounts=[];events=[]
fields=['unique','reasonable','energy','gap','joint','joint_unique','slots','native_parse','raw_valid','covered','graph_unique','proposals','dist_sum','dist_n','eligible','node_n','node_ok','multi_graphs','full']
dmatch=['pm','base','added','lost','net','shared','uncertain','asym','errors']
denom={'native_parse':'proposals','raw_valid':'proposals','covered':'proposals','eligible':'proposals','node_ok':'node_n','multi_graphs':'proposals'}
for g in ['all','reference','hard','simple','medium','binary_repeat','complex_multi','large','proxy_multi','proxy_repeat','proxy_large']:
 chosen=[r for r in meta if pick(r,g)]
 if not chosen:continue
 ids=[r['target'] for r in chosen]
 # Reference draw: resample its three composition arities. Hard draw: resample the three locked difficulty types.
 tags=['ref'+str(len(ast.literal_eval(x['formula']))) if x['panel']=='reference' else x['group'] for x in chosen]
 w=weights(tags)
 timed=g in ('all','reference','hard')
 if timed:
  bids=sorted(set(r['block'] for r in chosen))
  wb=weights(['ref' if int(z)<3 else 'hard' for z in bids])
 for sd in ['both']+list(map(str,cfg['seeds'])):
  good=lambda r:sd=='both' or r['seed']==sd
  prefix=dict(group=g,seed=sd,n=len(ids))
  metrics={};rates={};vectors={}
  for a in arms:
   v=matrix([r for r in p if r['arm']==a and good(r)],'target',ids,fields)
   assert np.all(v[:,6]==(6 if sd=='both' else 3))
   vectors[a]=v[:,0]
   sums=dict(zip(fields,(w@v).T))
   metrics[a]={}
   for key in fields:
    if key in ('dist_sum','slots','dist_n','proposals','node_n'):continue
    if key=='graph_unique':metrics[a][key]=6*sums[key]/sums['proposals']
    elif key=='full':metrics[a][key]=300*sums[key]/sums['slots']
    else:metrics[a][key]=100*sums[key]/sums[denom.get(key,'slots')]
   metrics[a]['distance']=smartdiv(sums['dist_sum'],sums['dist_n'])
   metrics[a]['nunique']=sums['unique']
   if timed:
    m=matrix([r for r in b if r['arm']==a and good(r)],'block',bids,['unique','cold','gen','b3','b3_inner','check','forward'])
    vals=(wb@m).T;rates[a]=dict(zip(['count','cold','gen','b3','b3_inner','check','forward'],vals))
    rates[a]['rate']=60*vals[0]/vals[1]
  for a in [x for x in arms if x!='A3']:
   diff=vectors['A3']-vectors[a]
   pair=dict(**prefix,ref=a,win=sum(diff>0),tie=sum(diff==0),loss=sum(diff<0))
   for key in metrics[a]:
    arr=metrics['A3'][key]-metrics[a][key]
    paired.append(dict(**pair,metric=key,**ci(arr)))
   paired.append(dict(**pair,metric='relative_unique_pct',**ci(100*(smartdiv(metrics['A3']['unique'],metrics[a]['unique'])-1))))
   raw=matrix([r for r in e if r['control']==a and good(r)],'target',ids,dmatch)
   assert np.array_equal(raw[:,4],diff)
   match=dict(zip(dmatch,(w@raw).T))
   mcounts.append(dict(**prefix,ref=a,**{k:int(v[0]) for k,v in match.items()}))
   for key in ('added','lost','shared','net'):
    events.append(dict(**prefix,ref=a,metric=key+'_per_pool',**ci(match[key]/(len(ids)*(2 if sd=='both' else 1)))))
   if timed:
    for key in ['cold','rate','gen','b3','b3_inner','forward','check']:
     time.append(dict(**prefix,ref=a,blocks=len(bids),metric=key+'_pct',**ci(100*(smartdiv(rates['A3'][key],rates[a][key])-1))))
for name,rr in [('effects',paired),('time_effects',time),('match_counts',mcounts),('match_effects',events)]:dumpcsv(J/(name+'.csv'),rr)
poolwide=[]
for z in meta:
 for sd in cfg['seeds']:
  select={r['arm']:r for r in p if r['target']==z['target'] and int(r['seed'])==sd}
  poolwide.append(dict(target=z['target'],seed=sd,panel=z['panel'],group=z['group'],**{a:select[a]['unique'] for a in arms},**{a+'_pass':select[a]['native_parse'] for a in arms}))
dumpcsv(J/'paired_deliveries.csv',poolwide)
rounds=[]
for bi in range(6):
 for sd in cfg['seeds']:
  data={v['arm']:v for v in b if int(v['block'])==bi and int(v['seed'])==sd}
  rounds.append(dict(block=bi,seed=sd,**{a:float(data[a]['rate']) for a in arms},**{a+'_N':data[a]['unique'] for a in arms},**{a+'_delta_pct':100*(float(data['A3']['rate'])/float(data[a]['rate'])-1) for a in arms if a!='A3'}))
dumpcsv(J/'paired_blocks.csv',rounds)
print('paired estimands',len(paired),'timing',len(time))
