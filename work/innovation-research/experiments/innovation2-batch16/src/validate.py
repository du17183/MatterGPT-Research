"""Cross-check selector optima by a direct loop over the numerical archive."""
from common import *
from itertools import groupby
for r in csvs(D/'provenance.csv'):
 assert hashlib.sha256((B/r['copy']).read_bytes()).hexdigest()==r['sha256']
def unit(r):return (r['cohort'],r['decode'],r['target'],int(r['seed']))
def abc(s):return tuple(sorted(json.loads(s)))
chosen={(unit(r),r['method']):r for r in csvs(R/'selection.csv')}
source={unit(k):p for n in [115,116] for p,k in pools(n)}
assert len(source)==1392 and len(chosen)==1392*9
u=Counter();diag=defaultdict(Counter)
with (R/'combinations.csv').open() as file:
 for h,items in groupby(csv.DictReader(file),key=unit):
  p=source.pop(h);r=p['rows'];d=p['distance']
  m=diag[h[:2]];m['pools']+=1
  a={abc(x['draws']):x for x in items};assert len(a)==56 and set(a)==set(combinations(range(8),3))
  base=abc(chosen[h,'A2']['draws']);assert a[base]['d4']=='1'
  good={i for i,v in enumerate(r) if v['valid'] and v['score']!=None and v['fingerprint'] and v['P0_error']<=.35}
  has_bad_triangle=False
  def count(t,threshold):
   rr=[r[i] for i in t if r[i]['valid'] and (r[i]['score'] or 0)>=threshold]
   return len(rr),len({v['e3'] for v in rr})
  def dom(t):
   return all(all(l>=b for l,b in zip(count(t,y),count(base,y))) for y in {0,*[v['score'] for v in r if v['score']!=None]})
  for t,o in a.items():
   dist=[d[i][j] for i,j in combinations(t,2)]
   if all(r[i]['valid'] for i in t) and max(dist)*2>sum(dist)+1e-12:has_bad_triangle=True
   assert abs(sum(dist)/3-float(o['geometry']))<1e-12
   assert min(dist)==float(o['minimum'])
   assert all(sum(bool(r[i][k]) for i in t)==round(3*float(o[k])) for k in quality)
   assert count(t,0)[1]==int(o['e3_unique'])
   assert len({r[i]['cluster'] for i in t if r[i]['valid']})==int(o['geometry_clusters'])
   ok=set(t)<=good if len(good)>=3 else t==base
   N=all(l>=b for l,b in zip(count(t,0),count(base,0)))
   Q=all(float(o[y])>=float(a[base][y]) for y in quality)
   assert [int(o[x]) for x in ['N','NQ','P0','F','A6','Strict','A5']]==[N,N and Q,ok,ok and N,ok and N and Q,ok and N and Q and float(o['q'])>=float(a[base]['q']),ok and dom(t)]
  for flag in ['All','N','F']:
   for y in ['joint','q']:
    pair={t:(float(x[y]),float(x['geometry'])) for t,x in a.items() if int(x[flag])}
    for t,(i,j) in pair.items():
     assert int(a[t]['front_'+flag+'_'+y])==int(not any(v>=i and w>=j and (v>i or w>j) for v,w in pair.values()))
  for name,flag,metric in [('A4','P0','geometry'),('A4E','F','geometry'),('A4C','F','geometry_clusters'),('A5','A5','geometry'),('A6','A6','geometry')]:
   ix=abc(chosen[h,name]['draws'])
   assert a[ix][flag]=='1' and float(a[ix][metric])==max(float(z[metric]) for z in a.values() if int(z[flag]))
   assert int(a[ix]['e3_unique'])==int(chosen[h,name]['e3_unique'])
  m['triangle_violation_pools']+=int(has_bad_triangle)
  m['fewer_3_good']+=len(good)<3
  for method in ['A4','A4E','A4C','A5','A6']:
   ix=abc(chosen[h,method]['draws'])
   m[method+'_different']+=ix!=base
   m[method+'_lower_joint']+=float(a[ix]['joint'])<float(a[base]['joint'])
   m[method+'_any_quality_loss']+=any(float(a[ix][y])<float(a[base][y]) for y in quality)
   m[method+'_lower_E3']+=int(a[ix]['e3_unique'])<int(a[base]['e3_unique'])
  u['sets']+=len(a)
assert not source and u['sets']==77952
ref=D/'references';ph=csvs(ref/'physical_same_composition_pairs.csv')
joint=[x for x in ph if x['paired_converged']=='True']
assert len(ph)==12 and len(joint)==6 and all(x['matched_after']=='False' for x in joint)
e=[float(x['D4_minus_D2_Eafter']) for x in joint]
assert min(e)>0 and abs(mean(e)-read(ref/'decision.json')['cpu_evidence']['mean'])<1e-12
risk=csvs(ref/'heldout_risk_scores.csv');assert len(risk)==40
report=dict(pairs=len(ph),joint=len(joint),min_diff=min(e),max_diff=max(e),mean_diff=mean(e),**{y:sum(x[y+'_status']=='CONVERGED' for x in ph) for y in ['D2','D4']},**{v+'_brier':mean((float(x[v])-(x['converged']=='True'))**2 for x in risk) for v in ['base','two_feature']})
assert report['D2']==9 and report['D4']==6
for x in csvs(R/'sensitivity_summary.csv'):
 if x['method']=='SlotCount':assert int(x['different_from_A5'])==0
print(json.dumps({'combinations':u['sets'],'physical':report,'panels':{'_'.join(k):v for k,v in diag.items()}},indent=2))
