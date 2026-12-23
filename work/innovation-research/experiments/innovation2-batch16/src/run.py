"""Frozen endpoint replay only. No model, no simulation, no fresh B3."""
from common import *
from time import perf_counter_ns
def uq(a,r):
 return len({r[i]['e3'] for i in a if r[i]['valid']})
def profile(a,r):
 # Sorted survival thresholds for the occupied slots and best member of each E3 class.
 best={};values=[]
 for i in a:
  if not r[i]['valid']:continue
  v=r[i]['score'] or 0.;values.append(v)
  e=r[i]['e3'];best[e]=max(best.get(e,0.),v)
 return sorted(values,reverse=True),sorted(best.values(),reverse=True)
def dominates(candidate,ref):
 return all(len(x)>=len(y) and all(a>=b for a,b in zip(x,y)) for x,y in zip(candidate,ref))
def feasible(a,r,good,b):
 return all(i in good for i in a) if len(good)>=3 else a==b
def value(a,d):
 return math.fsum(d[i][j] for i,j in combinations(a,2))/3
def score(a,r):
 return math.fsum(r[i]['score'] or 0. for i in a)/3
def keys(a,r,d,cover):
 return ((len({r[i]['cluster'] for i in a if 'cluster' in r[i]}),) if cover else ())+(
  value(a,d),score(a,r),tuple(-i for i in a))
basic={'A0':'D1','A1':'D2','A2':'D4','A3':'D3'}
def choose(m,r,d,s,t):
 if m in basic:return tuple(take(r,d,basic[m],3,s,t,.5)[0])
 good=tuple(i for i,x in enumerate(r) if eligible(x))
 if len(good)<3:return tuple(take(r,d,'D4',3,s,t)[0])
 choices=list(combinations(good,3))
 if m!='A4':
  b=take(r,d,'D4',3,s,t)[0];count=uq(b,r)
  choices=[a for a in choices if uq(a,r)>=count]
  if m=='A5':
   ref=profile(b,r)
   choices=[a for a in choices if dominates(profile(a,r),ref)]
 return max(choices,key=lambda a:keys(a,r,d,m=='A4C'))
def test(a,r,d,b,good):
 if not feasible(a,r,good,b):return False
 if uq(a,r)<uq(b,r):return False
 return all(sum(r[i][k] for i in a)>=sum(r[i][k] for i in b) for k in quality)
def oracle(r,d,s,t):
 b=tuple(sorted(take(r,d,'D4',3,s,t)[0]));good=set(i for i,v in enumerate(r) if eligible(v))
 return max((a for a in combinations(range(len(r)),3) if test(a,r,d,b,good)),key=lambda a:keys(a,r,d,False))
def pareto(items,y):
 # Two maximized axes. Keep every tied identity.
 by=defaultdict(list);out=set();prev=-1.
 for a,v in items.items():by[v[y]].append((v['geometry'],a))
 for k in sorted(by,reverse=True):
  mx=max(z[0] for z in by[k])
  if mx>prev:
   out.update(a for g,a in by[k] if g==mx);prev=mx
 return out
methods=list(basic)+['A4','A4E','A4C','A5','A6']
def evaluate(p,k):
 s,t=k['seed'],k['target'];r=p['rows'];d=p['distance'];n=len(r)
 # Reject access to evaluation proxies from all deployed comparators.
 fields=['valid','score','fingerprint','P0_error']
 full={m:[{f:x[f] for f in (fields+(['e3'] if m in ['A4E','A4C','A5'] else [])+(['cluster'] if m=='A4C' and 'cluster' in x else []))} for x in r] for m in methods}
 def run(m):return oracle(r,d,s,t) if m=='A6' else choose(m,full[m],d,s,t)
 chosen={m:run(m) for m in methods}
 times=defaultdict(list)
 for i in range(7):
  for m in methods[i:]+methods[:i]:
   start=perf_counter_ns();a=run(m);elapsed=perf_counter_ns()-start
   assert a==chosen[m]
   times[m].append(elapsed/1000)
 b=tuple(sorted(chosen['A2']));good=set(i for i,v in enumerate(r) if eligible(v))
 ref=profile(b,r);sets={}
 for a in combinations(range(n),3):
  j=measure(p,list(a),n)
  z={y:j[y] for y in metrics+['e3_unique','cluster_coverage','e3_coverage','angle_geometry','geometry_clusters','unique_conditional_geometry']}
  z.update(geometry=value(a,d),minimum=min(d[i][l] for i,l in combinations(a,2)),q=score(a,r),eligible_selected=len(good.intersection(a)))
  assert abs(j['geometry']-z['geometry'])<1e-14
  sets[a]=z
 base=sets[b];groups=defaultdict(dict)
 for a,z in sets.items():
  N=z['valid']>=base['valid'] and z['e3_unique']>=base['e3_unique']
  F=feasible(a,r,good,b);Q=all(z[y]>=base[y] for y in quality)
  flags=dict(All=True,N=N,NQ=N and Q,P0=F,F=F and N,A6=F and N and Q,
        Strict=F and N and Q and z['q']>=base['q'],A5=F and N and dominates(profile(a,r),ref))
  for name,yes in flags.items():
   if yes:groups[name][a]=z
  z.update({name:int(val) for name,val in flags.items()})
 assert len(sets)==56 and all(b in o for o in groups.values())
 for m,g in [('A4','P0'),('A4E','F'),('A5','A5'),('A6','A6')]:
  assert tuple(sorted(chosen[m]))==max(groups[g],key=lambda a:keys(a,r,d,False))
 assert tuple(sorted(chosen['A4C']))==max(groups['F'],key=lambda a:keys(a,r,d,True))
 assert sets[tuple(sorted(chosen['A4C']))]['geometry_clusters']==max(v['geometry_clusters'] for v in groups['F'].values())
 summaries=[]
 for g,v in groups.items():
  out=dict(group=g,count=len(v))
  for y in ['geometry','minimum','cluster_coverage','e3_coverage']:
   win=max(v,key=lambda a:((v[a][y] if v[a][y] is not None else -1),keys(a,r,d,False)))
   out[y]=v[win][y];out[y+'_at']=win
   out[y+'_gain']=None if base[y] is None else v[win][y]-base[y]
  summaries.append(k|out)
 for g in ['All','N','F']:
  for y in ['q','joint']:
   front=pareto(groups[g],y)
   for a in sets:sets[a]['front_'+g+'_'+y]=int(a in front)
 selected=[]
 for m,order in chosen.items():
  a=tuple(sorted(order))
  selected.append(k|dict(method=m,draws=order,ids=[r[i]['id'] for i in order],us=statistics.median(times[m]),raw_us=times[m],eligible_pool=len(good))|sets[a])
 allsets=[k|dict(draws=a,d4=int(a==b))|v for a,v in sets.items()]
 return allsets,selected,summaries
if __name__=='__main__':
 combos=[];selected=[];oracle_rows=[]
 for n in [115,116]:
  for p,k in pools(n):
   a,s,h=evaluate(p,k);combos.extend(a);selected.extend(s);oracle_rows.extend(h)
  print(n,len(combos),len(selected),len(oracle_rows),flush=True)
 emit(R/'combinations.csv',combos);emit(R/'selection.csv',selected);emit(R/'oracle.csv',oracle_rows)
 emit(R/'pareto.csv',[z for z in combos if any(x.startswith('front_') and z[x] for x in z)])
 print('PASS',len(combos))
