"""Portable read-only checks. CPU only. Requires numpy, scipy. Paths are archive-relative."""
import sys,csv,json,hashlib,os
from pathlib import Path as P
from collections import Counter,defaultdict
from statistics import median
import numpy as np
os.chdir(P(__file__).resolve().parent.parent)
sys.path.insert(0,'raw/frozen')
import analyze116_aligned as f
def load(s):return json.loads(P(s).read_bytes())
def table(s):
 with open(s,encoding='utf-8-sig') as h:return list(csv.DictReader(h))
def sha(s):return hashlib.sha256(P(s).read_bytes()).hexdigest()
def pct(x,y):return (1-x/y)*100
def near(x,y):assert abs(x-y)<.00501,(x,y)
if not __debug__:raise RuntimeError('Run without -O')
for base in ('old','new'):
 old=base=='old'
 f.M,f.D=(P('raw/P116/manifests'),P('raw/P116/data')) if old else (P('config'),P('raw'))
 pools,ix=f.paired('test')
 a,b,c,_=f.select(pools)
 def ids(rows):return {(r['id'],r['cell'],str(r['rank']),r['reason']) for r in rows if str(r['selected'])=='True'}
 assert ids(c)==ids(table('results/'+base+'_ledger.csv'))
 if old:assert ids(c)==ids(table(f.D/'test/selection_ledger.csv'))
 x=Counter();v=Counter();q=defaultdict(list)
 for r in a:x[r['decode']]+=round(r['valid']*8)
 assert x==({'C0':2130,'C2':2765} if old else {'C0':147,'C2':244})
 for r in b:v[r['cell']]+=int(r['e3_unique']);q[r['cell']].append(r['geometry'])
 assert [v[k] for k in 'CD']==([1072,1129] if old else [106,105])
 if old:near(100*(np.mean(q['D'])/np.mean(q['C'])-1),52.60)
 rr=defaultdict(lambda:defaultdict(float))
 for r in a:rr[r['target']][r['decode']]+=r['valid']/3
 n=len(rr);z=np.array([rr[t]['C2']-rr[t]['C0'] for t in sorted(rr)])
 boot=np.random.default_rng(1152026).multinomial(n,np.repeat(1/n,n),size=20000)
 ci=np.percentile(boot@z/n*100,[2.5,97.5])
 for j,k in zip([100*np.mean(z),*ci],([20.67,16.93,24.61] if old else [33.68,19.10,48.61])):near(j,k)
 endpoints=Counter()
 for r in load(f.D/'test/evaluation/work/endpoint_records.json'):
  g=r['geometry'];i=r['record_id'];assert r['token_ids']==ix[i]['token_ids']
  ref=f.D/"test/evaluation/work/p96/work"/str(g.get("key"))/"guarded_result.json"
  if ref.exists():
   h=load(ref)
   if h.get("geometry_endpoint") or h.get("diagnostics",{}).get("geometry_endpoint"):endpoints[r["policy"]]+=1
  if not g['valid']:continue
  for k,hh in [('cif','cif_sha256'),('structure_json','structure_sha256')]:
   p=f.D/'test/evaluation/work/p96'/g[k].split('/evaluation/work/p96/')[-1]
   assert sha(p)==g[hh],p
 assert endpoints==({"C0":2131,"C2":2767} if old else {"C0":147,"C2":246})
 print('P116',base,len(ix),dict(x),len(ids(c)),ci,dict(v))
 if old:hist=ix
 else:
  assert all(r['token_ids']==hist[k]['token_ids'] and r['slices']==hist[k]['slices'] for k,r in ix.items())
r=table('Thesis_04_C2_Reproduction.csv')
assert [sum(t[k]=='True' for t in r) for k in ('token_equal','both_cif','pair_match','cif_equal')]==[576,391,298,0]
assert sum(int(t['chosen_equal']) for t in table('results/historical_logits_replay.csv'))==165546
print('cross-machine tokens 576/576, structural flags 298/391, byte flags 0/391')
for pr,goal in [('native',7.05),('hard',5.14)]:
 x=[r for r in table('results/P406/p406_per_case.csv') if r['protocol']==pr];assert len(x)==58
 assert sum(r['status']=='UNIQUE_CIF' and r['trajectory_exact']==r['cif_bytes_exact']=='True' for r in x)==51
 near(pct(sum(float(r['b3_seconds']) for r in x),sum(float(r['serial_seconds']) for r in x)),goal)
 print('P406',pr,goal)
 for fil,base,test,wall,core in [('raw/W46_raw.csv','A1','A5',6.16 if pr=='native' else 4.44,19.43 if pr=='native' else 18.04),('raw/W47_raw.csv','G','B',1.57 if pr=='native' else 1.79,1.61 if pr=='native' else 1.81),('Thesis_04_B3_Reproduction.csv','T','B',-.19 if pr=='native' else 1.12,-.16 if pr=='native' else 1.14)]:
  a=[r for r in table(fil) if r['protocol']==pr]
  for field,expected in [('wall_s',wall),('core_s',core)]:
   by=defaultdict(list)
   for r in a:by[r['arm'],r['id']].append(float(r[field]))
   def total(m):return sum(median(x) for (g,i),x in by.items() if g==m)
   near(pct(total(test),total(base)),expected)
  print(fil,pr,wall,core)
 for arm,goal in [('B',[84,84,84]),('N',[50,52,82]),('R',[0,7,81])]:
  u=[z for z in table('raw/W47_raw.csv') if z['protocol']==pr and z['arm']==arm]
  assert [sum(float(z[k]) for z in u) for k in ('trajectory_match','cif_exact','structure_match')]==goal
assert len(table('raw/W46_raw.csv'))==2016
assert [sum(int(z[k]) for z in table('raw/new_perturb.csv')) for k in ['perturb_ok','perturb','fg_ok','fg']]==[16884,16884,430,430]
for file,count,keys in [('new_state',144,'states task warn'),('new_match',72,'byte match')]:
 a=table('raw/'+file+'.csv');assert len(a)==count and all(int(r[k])==1 for k in keys.split() for r in a)
for arm,over,half in [('B0',392,0),('B1',0,238),('B2-workers',0,0),('B2-map',0,0),('B3',0,0)]:
 a=[r for r in table('raw/budget.csv') if r['arm']==arm];assert len(a)==420
 assert sum(int(r['excess'])>0 for r in a)==over
 assert sum(int(r['uncommitted_or_partial'])>0 for r in a)==half
print('W47 matches, supplementary 16884/430/144/72 and budget 420 PASS')
for s in ['A0','A3']:near(load('results/P410.json')['historical_service_replay'][s]['unique_per_min_replay'],70.50 if s=='A0' else 52.92)
for name,arms,expected in [('i11-factorial',['fixed','six','auto'],[26.55,16.77]),('wave48',['jit','auto'],[3.14]),('wave49',['S0','S3'],[2.60])]:
 x=table('raw/i11/'+name+'.csv')
 if name.startswith('i11'):
  x=[i for i in x if i['block'].startswith('formal-') and i['k'] in ('0','1')]
  for k in '01':
   for b in 'abcdef':
    v={r['arm']:r for r in x if r['k']==k and r['block']=='formal-'+b}
    def speed(r):return float(r['unique'])*60/float(r['seconds'])
    assert speed(v['auto'])>1.1*speed(v['fixed'])
    assert all(int(v['auto'][f])>=int(v['fixed'][f]) for f in ['valid','joint','gap','eform'])
 def rate(a):
  z=[r for r in x if r['arm']==a]
  return sum(int(r['unique']) for r in z)*60/sum(float(r['seconds']) for r in z)
 for a,d in zip(arms,expected):near(100*(rate(arms[-1])/rate(a)-1),d)
 print(name,expected)
assert sha('Thesis_09_Supervisor_Presentation.pptx')==load('logs/deck.validation.json')['finalSha256']
print('PORTABLE_REPLAY_PASS')
