"""Preregistered seconds contrasts. Only independent panel identities are resampled."""
import itertools,math
from metrics import *
from switches import CELLS
P=read(B/'config/protocol.json')
main=list(CELLS)
code={v:k for k,v in CELLS.items()}
names=P['arms']
labels=dict(fixed='固定共享快版',ordinary='DP＋普通延迟加载',six='原六候选',d='仅 D',p='仅 P',c='仅 C',dp='DP',dc='DC',pc='PC',auto='DPC 完整版')
KEYS=('valid','eform','gap','joint')
loads={'low':'轻','mid':'中','high':'重'}
def rows():
 return read(A/'blocks.json')
def formal_rows(t):
 return {k:v for k,v in t.items() if not k.endswith(':2')}
def num(z):return int(z[-1])+1
def tag(z):return z[7].upper()+str(num(z))
def savecsv(name,data):
 if not data:return
 with (A/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)))
  w.writeheader();w.writerows(data)
def pct(a,b):return (a/b-1)*100
def pool(vals):
 vals=list(vals)
 agg={q:sum(t[q] for t in vals) for q in ['seconds','valid','unique','joint','gap','eform','full','proposals','tok','b3','p0_records','p0_service','guard_count']}
 agg.update(count=len(vals),rate=60*agg['unique']/agg['seconds'],rss=max(t['rss_max_mib'] for t in vals))
 return agg
def summaries(t):
 return {n:pool(r[n] for r in t.values()) for n in names}
def gate(r):
 u=r['auto'];b=r['fixed'];s=r['six']
 q={key:u[key]-b[key] for key in KEYS}
 return dict(gain_fixed=pct(u['rate'],b['rate']),gain_six=pct(u['rate'],s['rate']),performance=u['rate']>1.1*b['rate'],sixspeed=u['rate']>1.1*s['rate'],quality=min(q.values())>=0,diffs=q,
             unique_change=u['unique']-b['unique'],time_margin=u['unique']*b['seconds']/(1.1*b['unique'])-u['seconds'])
def decision(t):
 sm=summaries(t);a=sm['auto'];s=sm['six'];f=sm['fixed']
 flags={z:gate(v) for z,v in t.items()}
 checks=dict(each=all(v['performance'] for v in flags.values()),quality=all(v['quality'] for v in flags.values()),prior=a['rate']>sm['dp']['rate'],five=a['rate']>=1.05*max(f['rate'],s['rate']),same=all(a[q]>=s[q] for q in (*KEYS,'unique')))
 return dict(arms=sm,panels=flags,gate=checks,passed=all(checks.values()))
def mask(selected):
 return code[''.join('1' if f in selected else '0' for f in 'DPC')]
def measure(r,field='seconds'):
 # Positive interactions mean more saving together than predicted additively.
 def c(enabled):return r[mask(enabled)][field]
 z={};S=set('DPC')
 for factor in 'DPC':
  j={factor};a,b=sorted(S-j);A1={a};B1={b}
  delta=[c(x)-c(x|j) for x in [set(),A1,B1,S-j]]
  z[factor+'_average']=st.mean(delta)
  z[factor+'_alone']=delta[0];z[factor+'_remove']=delta[3]
  z[factor+'_shapley']=(2*delta[0]+delta[1]+delta[2]+2*delta[3])/6
  z[factor+'_with_'+a]=delta[1];z[factor+'_with_'+b]=delta[2]
 def interaction(a,b,v):return c(v|{a})+c(v|{b})-c(v)-c(v|{a,b})
 for a,b in itertools.combinations('DPC',2):
  z[a+b+'_interaction']=(interaction(a,b,set())+interaction(a,b,S-{a,b}))/2
 z['DPC_interaction']=interaction('D','P',{'C'})-interaction('D','P',set())
 z['total']=c(set())-c(S)
 assert math.isclose(sum(z[j+'_shapley'] for j in 'DPC'),z['total'],abs_tol=1.e-7)
 return z
def boot(t):
 import numpy as np
 # Cluster = original panel; both seed runs in the same resampled row.
 clusters=sorted({z[:-2] for z in t})
 assert len(clusters)==6
 which=np.array(list(itertools.product(range(6),repeat=6)),dtype=np.int8)
 def pair(get):
  return np.array([sum(get(t[g+':'+str(i)]) for i in [0,1]) for g in clusters],dtype=np.float64)
 def bounds(b):
  return [float(j) for j in np.quantile(b,[.025,.975])]
 res={};algs={}
 effects={z:measure(r) for z,r in t.items()}
 for key in list(next(iter(effects.values()))):
  pairs=np.array([st.mean([effects[g+':'+str(i)][key] for i in [0,1]]) for g in clusters])
  cells=[a[key] for a in effects.values()]
  dist=pairs[which].mean(axis=1)
  res[key]=dict(mean=st.mean(cells),median=st.median(cells),wins=sum(x>0 for x in cells),lohi=bounds(dist),min=min(cells),max=max(cells),
                by_load={l:st.mean([effects[z][key] for z in t if t[z]['auto']['load']==l]) for l in loads},
                by_round=[st.mean(effects[z][key] for z in t if num(z)==j) for j in (1,2)])
 def ratio(n):
  x=pair(lambda r:r[n]['unique']);y=pair(lambda r:r[n]['seconds'])
  return x.sum()/y.sum(),x[which].sum(axis=1)/y[which].sum(axis=1)
 a0,a=ratio('auto')
 for n in names:
  b0,b=ratio(n)
  algs[n]=dict(net=pct(float(a0),float(b0)),lohi=bounds(pct(a,b)),wins=sum(r['auto']['rate']>r[n]['rate'] for r in t.values()),threshold=sum(r[n]['rate']>1.1*r['fixed']['rate'] for r in t.values()),same=sum(r[n]['rate']>1.1*r['six']['rate'] for r in t.values()))
 return dict(effects=res,performance=algs)
def compute():
 t=rows();f=formal_rows(t)
 if not f:return
 overall={'gates':{z:gate(r) for z,r in f.items()}}
 facts=[];components=[]
 for k,r in f.items():
  xx=measure(r)
  facts.append(dict(block=k,load=r['six']['load'],**xx))
  for field in ['ready','geom_s','p0_s','p0_service','alignn_s','d4_ready','d4_setup','last_b3','residual_after_b3','svc_inner','svc_relax','gen']:
   components.append(dict(block=k,load=r['six']['load'],metric=field,**measure(r,field)))
 savecsv('factorial.csv',facts);savecsv('component_effects.csv',components)
 for i in [1,2]:
  part={z:x for z,x in f.items() if num(z)==i}
  if len(part)==6:overall['round'+str(i)]=decision(part)
 if len(f)==12:
  overall['bootstrap']=boot(f)
  overall['aggregate']=summaries(f)
  overall['load']={l:summaries({k:r for k,r in f.items() if r['six']['load']==l}) for l in loads}
  overall['both_pass']=all(overall['round'+str(i)]['passed'] for i in [1,2]) and not read(A/'differences.json')
 repeats=[]
 for z,r in t.items():
  if z.endswith(':2'):
   for n,x in r.items():
    old=t[z[:-1]+'0'][n]
    repeats.append(dict(block=z,arm=n,first=old['seconds'],repeat=x['seconds'],delta=x['seconds']-old['seconds'],gain=pct(x['rate'],old['rate']),unique=x['unique'],vs_fixed=pct(x['rate'],r['fixed']['rate']),vs_six=pct(x['rate'],r['six']['rate'])))
 savecsv('repeats.csv',repeats)
 overall['repeat']=repeats
 save(A/'summary.json',overall)
 print('predeclared primary comparisons',[(tag(k),round(q['gain_fixed'],2),round(q['gain_six'],2),q['quality']) for k,q in overall['gates'].items()])
 print('mean factorial seconds',[(j,round(st.mean(h[j+'_average'] for h in facts),3)) for j in 'DPC'])
if __name__=='__main__':compute()
