"""Checks independent of split scorer and replacement enumeration."""
from featurize import *
import ast
from importlib.metadata import version
def brute(record):
 atoms,ed=parse(record);n=len(atoms)
 paths=collections.defaultdict(list)
 for u,v,g in ed:paths[u].append((v,g));paths[v].append((u,tuple(-h for h in g)))
 ret=np.zeros((n,6))
 for i in range(n):
  start=(i,0,0,0);z={start:1.}
  for t in range(6):
   step=collections.defaultdict(float)
   for (u,x,y,a),p in z.items():
    for v,(q,b,c) in paths[u]:step[v,x+q,y+b,a+c]+=p/len(paths[u])
   ret[i,t]=step.get(start,0)
   assert abs(sum(step.values())-1)<1e-10
   z=step
 Z=np.stack([chem(a)for a in atoms])
 return np.r_[summarize(ret),((Z-Z.mean(0)).T@ret/n).ravel()]
def verify_sources():
 metrics=[];u={}
 for d in 'MJX':
  P,H=sets(d)
  u[d]=({x['formula']for x in P},{x['id']for x in P})
  z=np.load(A/f'features_{d}.npz')
  for i in np.linspace(0,len(P)-1,8,dtype=int):
   v=brute(P[i]);m=max(abs(v-z['zero'][i]));assert m<1e-9
   metrics.append(dict(source=d,material=P[i]['id'],error=float(m)))
  assert all(fold(q['el'])==q['fold'] for q in H)
  for q in H:
   assert q['el']==P[q['i']]['el']==P[q['j']]['el']
 for p,q in combinations(u,2):
  for i in [0,1]:assert not u[p][i]&u[q][i]
 emit(R/'brute_force.csv',metrics)
 print('Full propagation',len(metrics),max(x['error']for x in metrics))
def verify_stats():
 totals=[]
 for code in ['MM','MJ','MX','JJ','XX']:
  T=rows(R/f'traces_{code}.csv')
  p=[v for v in T if v['primary']=='1'];ctrl=read(R/f'ci_{code}.json')['primary']['sign']['best']
  for group in ['primary','zero','positive','small']:
   g=p if group=='primary' else [q for q in p if (min(float(q['ga']),float(q['gb']))==0)==(group=='zero')]
   if group=='small':g=[q for q in T if q['same']=='1' and 0<abs(float(q['ga'])-float(q['gb']))<.5]
   for method in sorted(set(['pair_full','pair_simple','pair_quotient',ctrl,'ridge'])):
    by=collections.defaultdict(list);raw=[]
    for q in g:
     val=float(q[method]);tie=abs(val)<=1e-9
     hit=.5 if tie else int((float(q['ga'])>float(q['gb']))==(val>0))
     by[q['formula']].append(hit);raw.append(hit)
    avg=np.mean([np.mean(val)for val in by.values()])
    if group!='zero':
     line,=[v for v in rows(R/f'metrics_{code}.csv')if v['method']==method and v['subset']==group]
     assert abs(avg-float(line['macro']))<1e-7
    totals.append(dict(panel=code,subset=group,model=method,pairs=len(g),formulas=len(by),score=sum(raw),macro=round(float(avg),8)))
 emit(R/'strata.csv',totals)
def verify_cap():
 cases=collections.defaultdict(dict)
 slots={(q['target_id'],int(q['draw'])):q for q in rows(A/'q01_slots.csv')}
 for h in rows(A/'q01_combos.csv'):
  cases[h['target']].setdefault(h['kind'],[]).append(h)
 def score(t,sel):return sorted(abs(float(slots[t,i]['gap'])-float(slots[t,i]['reference_gap'])) for i in sel)
 def sel(h):return set(ast.literal_eval(h['order']))
 def n(x):return int(x['joint_unique'])
 checks=[]
 for name in ('A3','A5'):
  for dt in (0.,.01,.032,.03204888105392456,.03205,.05,.10,.25,.50):
   tot=0;gain=[]
   for t,case in cases.items():
    b,=case[name];a=n(b)
    for v in case['combo']:
     if n(v)<=a or float(v['b3_service_s_sum'])>float(b['b3_service_s_sum'])+1e-10:continue
     if any(int(v[k])<int(b[k])for k in ('reasonable','unique','d4_unique','eform_hit','gap_hit')):continue
     x=sel(b)-sel(v);y=sel(v)-sel(b)
     if not x or any(slots[t,i]['valid']!='True' for i in x|y):continue
     deltas=[m-z for m,z in zip(score(t,x),score(t,y))]
     if min(deltas)>0 and min(deltas)>=dt:a=n(v)
    if a>n(b):gain.append(t)
    tot+=a
   profile=[v for v in rows(R/'margin_frontier.csv') if v['base']==name and v['cap']=='1']
   assert tot==int(profile[0]['baseline'])+sum(float(p['required_margin_at_most'])>=dt for p in profile)
   checks.append(dict(baseline=name,proxy_margin=dt,ceiling=tot,targets=' '.join(gain)))
 emit(R/'sorted_distances.csv',checks)
 print('Q01 independent sorted-distance checks',len(checks))
if __name__=='__main__':verify_sources();verify_stats();verify_cap()
