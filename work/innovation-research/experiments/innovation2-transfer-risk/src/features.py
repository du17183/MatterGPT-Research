"""Only query formulas, chemistry and the static reference library. No query coordinates or outcomes."""
from shared import *
from itertools import permutations,combinations
from concurrent.futures import ProcessPoolExecutor
def init():
 global p,ref,lookup,eligible,els,banksets,mat
 p=lib();ref=list(p.byid.values());banksets=banks()
 # Strip even donor coordinate arrays. Retain only sizes and element labels per symmetry orbit.
 lookup=[(i,n,w,a,f) for i,n,w,a,seq,wy,sg,f in ref]
 els={s:p.elem(s) for s in get(D/'chemical_cost.json')}
 mat=p.cost
def chemical(f):
 z=[els[e]for e in f]
 vals=[mat[a,b]/1e6 for a,b in combinations(f,2)] or [0.]
 c=list(f.values());tot=sum(c)
 v=dict(Q_arity=len(f),Q_unit=tot,Q_maxcoef=max(c),Q_mincoef=min(c),Q_dominance=max(c)/tot,
        Q_ncoef=len(set(c)),Q_pairmin=min(vals),Q_pairmean=sum(vals)/len(vals),Q_pairmax=max(vals))
 for i,t in enumerate(['group','row','electronegativity','logradius','mendeleev']):
  a=[x[i] for x in z if x[i]!=None and math.isfinite(x[i])] or [0.]
  v['Q_'+t+'_avg']=sum(a)/len(a);v['Q_'+t+'_span']=max(a)-min(a)
 return v
def profile(f,ids):
 q=chemical(f);s=sum(f.values());e=sorted(f);h=len(e);shape=key(f)
 b=[];u=[];num=0
 for idx,n,w,species,g in lookup:
  if idx not in ids: continue
  if key(g)==shape:
   ds=[]
   for y in permutations(e):
    if not all(g[x]==f[a]for x,a in zip(g,y)):continue
    costs=[mat[x,a] for x,a in zip(g,y)]
    ds.append((sum(j*v for j,v in zip(g.values(),costs))/s/1e6,max(costs)/1e6))
   mean,worst=min(ds);num+=len(ds)
   b.append((mean,worst,idx,len(set(f)&set(g))/h))
  if n%s:continue
  caps=tuple(n//s*f[a] for a in e)
  if p.transitions(w,caps)==None:continue
  # Only summary statistics of the minimum chemical transfer cost. No structures are constructed.
  cost=[[mat[x,y] for y in e] for x in species]
  loss,assignment=p.assign(w,caps,cost)
  changed=len(set(zip(species,assignment)))!=h or len(set(species))!=h
  u.append((loss/n/1e6,max(cost[i][v] for i,v in enumerate(assignment))/1e6,idx,int(changed),len(w),len(g)))
 return q,sorted(b),sorted(u),num
def featurize(f,bb):
 union=set().union(*bb.values());q,b,u,_=profile(f,union)
 out={};nperm=math.prod(math.factorial(a) for a in Counter(f.values()).values())
 for name,allowed in bb.items():
  d=[v for v in b if v[2] in allowed]
  p0=[v for v in u if v[2] in allowed];n=len(d);K=6
  a=[v[0]for v in d];w=[v[1]for v in d]
  l=[v[0]for v in p0];z=[v[1]for v in p0]
  odd=[v for v in p0 if v[3]]
  # Unavailable chemical costs have a common value above the maximum scale.
  def at(a,i):return a[i] if len(a)>i else 10.
  top=a[:K];zeta=at([v[0]for v in odd],0)
  feat=q|dict(D_sources=n,D_possible=n*nperm,D_best=at(a,0),D_worst_at_best=at(w,0),
    D_six=at(a,5),D_gap12=at(a,1)-at(a,0),D_gap16=at(a,5)-at(a,0),
    D_shared_max=max([v[3]for v in d],default=0.),D_support=sum(math.exp(-x/.2) for x in a),
    D_first_mean=sum(top)/len(top) if top else 10.,
    P_sources=len(l),P_extra=len(l)-n,P_abs_gain=at(a,0)-at(l,0),P_gain6=at(a,5)-at(l,5),
    P_best=at(l,0),P_worst_at_best=at(z,0),P_six=at(l,5),P_gap12=at(l,1)-at(l,0),P_gap16=at(l,5)-at(l,0),
    P_worst_gain=at(w,0)-at(z,0),P_changed_min=zeta,P_change_gain=at(a,0)-zeta,
    P_changed_before_best=sum(v[0]<at(a,0) for v in odd),P_changed_among_low_cost=sum(v[3]for v in p0[:K]),
    P_source_arity_diff=p0[0][5]-len(f) if p0 else 0,P_orbits_per_element=p0[0][4]/len(f) if p0 else 0,
    P_competition=sum(v[0]<at(a,5) for v in odd),P_relative_support=sum(math.exp(-x/.2) for x in l)/(1e-6+sum(math.exp(-x/.2) for x in a)))
  assert all(math.isfinite(v)for v in feat.values())
  out[name]=feat
 return out
def job(z):
 q,panel=z;assert set(q)=={'id','formula'}
 bb=banksets if panel=='JV' else {'First':banksets['First']}
 return [dict(target=q['id'],panel=panel,bank=k,fold=fold(q['formula']),**v)for k,v in featurize(q['formula'],bb).items()]
if __name__=='__main__':
 init();t=time.perf_counter()
 inp=[(q,'MP')for q in get(D/'queries.json')]+[(q,'JV')for q in get(D/'external_queries.json')]
 with ProcessPoolExecutor(6)as pool:rows=[s for arr in pool.map(job,inp,chunksize=6)for s in arr]
 emit(OUT/'X.csv',rows)
 print('rows',len(rows),'seconds',time.perf_counter()-t,'pre-generation features',len(rows[0])-4)
