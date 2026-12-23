"""Scope audit. Original archive read only. Does not run inference or reconstruction."""
from pathlib import Path as P
from collections import Counter,defaultdict
import hashlib,os,json,csv,numpy as np
A,V,T,U,E=[P(os.environ[k])for k in ['A','V','T','U','E']]
def csvrows(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
def read(p):return json.loads(p.read_bytes())
def save(f,r):
 with open('evidence/'+f+'.csv','w')as g:
  w=csv.DictWriter(g,fieldnames=r[0]);w.writeheader();w.writerows(r)
def find(f,pat):return next(f.glob(pat))
d=find(V,'P407_P410_*')
srcs={'P400':find(A,'P396_P400_*/manifests/b_new_holdout.json'),'P406':find(V,'P401_P406_*/manifests/independent.json'),'development':find(V,'P401_P406_*/manifests/development.json')}
man={k:read(f)for k,f in srcs.items()}
alljobs=read(d/'manifests/formal_jobs.json')
w43=csvrows(find(E,'*wave43/raw/p410-by-target.csv'))
data=csvrows(find(d,'P408*/P408_By_Target.csv'))
targets=sorted({(x['category'],x['target']) for x in alljobs})
assert len(targets)==32 and len(alljobs)==1536
jids={q['id']:q for q in alljobs}
tids=set(j['target']for j in alljobs)
reqs={x['record_id']:x for x in read(U/'data/test/generated.json')}
assert all(j['raw']==reqs[j['id']]['slices'] and j['target']==reqs[j['id']]['target_id']for j in alljobs)
for k,co in man.items():
 print(k,len(co),'shared targets',len({q['target']for q in co}&tids),'shared records',len({q['id']for q in co}&jids.keys()))
 for q in co:
  if q['id'] in jids:assert q['raw']==jids[q['id']]['raw'] and q['seed']==jids[q['id']]['seed']
rows=[]
for cat,i in targets:
 earlier=[k for k,v in man.items() if any(x['target']==i for x in v)]
 matchids=[x['id']for c in man.values() for x in c if x['target']==i and x['id']in jids]
 by=[x for x in w43 if x['target']==i]
 assert len(by)==2 and all(q['prior_target_lists']=='|'.join(earlier) for q in by)
 row=dict(target=i,category=cat,earlier='|'.join(earlier),earlier_n=len(earlier),same_requests=len(matchids),shared_id='|'.join(matchids))
 for q in by:
  k=q['decode'];n=sum(1 for j in alljobs if j['target']==i and j['eligible'] and j['decode']==k)
  assert int(q['eligible_pairs'])==n;row[k+'_pairs']=n
  row[k+'_serial_s']=q['D01_seconds'];row[k+'_batch_s']=q['B3_seconds']
 for arm in ['A0','A1','A2','A3']:
  h,=[x for x in data if x['phase']=='formal'and x['arm']==arm and x['target']==i]
  row[arm+'_valid']=round(24*float(h['raw_valid_rate']))
  row[arm+'_unique']=round(9*float(h['d4_unique_per_slot']))
 rows.append(row)
save('cohort32',rows)
print(Counter(x['earlier'] for x in rows),sum(x['same_requests']for x in rows))
print('non-overlap', [r['target']for r in rows if not r['earlier']])
for k in ['C0','C2']:
 print(k,'eligible',sum(x[k+'_pairs']for x in rows))
for section,subset in [('all',rows),('prior',[q for q in rows if q['earlier']]),('other',[q for q in rows if not q['earlier']])]:
 print(section,'C0/C2 unique',*(sum(r[x+'_unique']for r in subset)for x in ['A0','A3']))
arm=csvrows(d/'tables/Table_12.csv')
speeds=[]
for j,b in enumerate(arm):
 label=b['arm']; s=float(b['replay_end_to_end_wall_s']);n=sum(x[label+'_unique'] for x in rows)
 assert n==[226,263,226,263][j] and sum(x[label+'_valid']for x in rows)==[496,684,496,684][j]
 t=60*n/s;assert abs(t-float(b['replay_d4_reasonable_unique_per_min']))<1e-9
 speeds.append(t)
save('replay32',arm)
print('rate',speeds,'fixed C2 gain, joint throughput change, time rise',*[100*(x-1) for x in (speeds[3]/speeds[1],speeds[3]/speeds[0],float(arm[3]['replay_end_to_end_wall_s'])/float(arm[0]['replay_end_to_end_wall_s']))])
rng=np.random.default_rng(407410);ns=Counter(x['category']for x in rows)
w=np.column_stack([rng.multinomial(n,[1/n]*n,size=20000)for _,n in sorted(ns.items())])
vals=np.array([(r['A3_unique']-r['A0_unique'])/9 for r in rows])
print('strata',ns,'diff pp',vals.mean()*100,np.quantile(w@vals/32,[.025,.975])*100)
pa=[read(q)for q in sorted((U/'data/test').glob('*_parity.json'))]
print('parity',len(pa),[sum(a[f] for a in pa)for f in ['first','fixed_group_bitwise','same','bitwise']],max(a['max_abs'] for a in pa))
assert all(q['first_top1_equal'] and q['common_legal_top1_equal'] for q in pa)
save('same_prefix',pa)
arms=[]
for exp in ['wave48','wave49']:
 xs=csvrows(T/'raw/i11'/(exp+'.csv'))
 for typ in sorted(set(q['arm']for q in xs)):
  sub=[q for q in xs if q['arm']==typ];n=sum(int(x['unique'])for x in sub);s=sum(float(x['seconds'])for x in sub)
  print(exp,typ,len(sub),n,s,n*60/s);arms.append(dict(study=exp,arm=typ,blocks=len(sub),n=n,seconds=s,rate=60*n/s))
save('cold_breakdown',arms)
print('PASS')
