from base13 import *
from itertools import groupby
from operator import itemgetter
import re
G={r['sha']:r for r in rows(D/'graphs.csv')}; inp=list(rows(R/'ledger.csv'))
ss=read(R/'sequences.json'); assert len(G)==len(ss)
for r in G.values():
 assert r['c2']==r['native']==r['forced']=='1'
 assert r['components']==r['route_cc'] and r['rank']==r['route_rank']
 assert (r['kind']!='unit' or r['log_lattice']=='1')==(r['log_cocycle']=='1' or r['log_lattice']=='1')
 assert r['impossible']==r['rank_impossible']
def graph(r):return G[r['sha']]
def typ(r):return graph(r)['kind']
def executed(r):return r['receipt']=='1'
def bad(r):return typ(r)!='unit'
def logs(r):return graph(r)['log_cocycle']=='1' or graph(r)['log_lattice']=='1'
def unitlog(r):return not bad(r) and logs(r)
def ttl(a,k):return math.fsum(float(r[k]) for r in a)
def picked(a,f):return [r for r in a if f(r)]
def desc(a):
 return dict(events=len(a),inputs=len({r['sha'] for r in a}),valid=sum(r['valid']=='1' for r in a),d4_valid=sum(r['d4']==r['valid']=='1' for r in a),selected_ids=sum(z['d4']=='1' for z in a),stages=sum(r['solver']=='1' for r in a),cpu_s=ttl(a,'cpu_s'),wall_s=ttl(a,'wall_s'))
na=[r for r in inp if r['native']=='1']; ex=picked(na,executed)
assert len(ex)==50678
assert all(r['lift']==graph(r)['lift'] and r['components']==graph(r)['components'] for r in ex)
assert all((r['status']=='PARAMETERIZED_FAMILY' or r['lattice']=='-1')==logs(r) for r in ex)
assert all(r['valid']=='0' and r['solver']=='0' for r in ex if logs(r))
assert all(r['slot']==r['receipt'] for r in na)
sets={'all':inp,'batches':[r for r in inp if r['exp'].startswith('innovation2-batch')]}
sets.update({k:[z for z in inp if z['cohort']==k] for k in sorted(set(z['cohort'] for z in inp))})
sets.update({k:[z for z in inp if z['exp']==k] for k in sorted(set(z['exp'] for z in inp))})
tbl=[];cost=[]
rules={'all':lambda r:True,'old_cc_rank':lambda r:typ(r) in ('disconnected','rank_low'),'disconnected':lambda r:typ(r)=='disconnected','rank_low':lambda r:typ(r)=='rank_low','index_high':lambda r:typ(r)=='index_high','exact':bad,'unit_log':unitlog,'native_logs':logs,'budget':lambda r:graph(r)['impossible']=='1'}
for k,group in sets.items():
 q=[z for z in group if z['native']=='1'];a=picked(q,executed)
 u={z['sha']:z for z in q}
 tbl.append(dict(sample=k,total=len(group),native=len(q),unique_inputs=len(u),unique_bad=sum(bad(z) for z in u.values()),bad=sum(bad(z) for z in q),index_high=sum(typ(z)=='index_high' for z in q),unit_log=sum(unitlog(z) for z in q),unknown_bad=sum(bad(z) and not executed(z) for z in q),slots=sum(z['slot']=='1' for z in group),executed=len(a),exec_bad=sum(bad(z) for z in a),exec_index=sum(typ(z)=='index_high' for z in a),exec_unit_log=sum(unitlog(z) for z in a),exec_deadline=sum(graph(z)['impossible']=='1' for z in a),reasonable=sum(z['valid']=='1' for z in a)))
 for label,f in rules.items():
  cost.append(dict(sample=k,filter=label,**desc(picked(a,f))))
save(D/'headroom.csv',tbl);save(D/'costs.csv',cost)
save(D/'flagged_requests.csv',[dict(**r,kind=typ(r),budget=graph(r)['impossible'],log_lattice=graph(r)['log_lattice'],log_cocycle=graph(r)['log_cocycle']) for r in na if logs(r)])
cr=[]
for tag in ('dev_six','dev_fixed','batch_other'):
 for (exp,run),arm in groupby(sets[tag],itemgetter('exp','run')):
  arm=list(arm);s=read(E/exp/'raw/blocks.json')
  name=run.split('-')[-1];key=run[5:-(len(name)+1)].rsplit('-',1)
  meta=s[':'.join(key)][name]
  assert len(arm)==meta['proposals'] and sum(int(z['valid']) for z in arm if executed(z))==meta['valid'],(run,exp)
  b=[z for z in arm if executed(z)];a=[z for z in b if logs(z)]
  cr.append(dict(sample=tag,exp=exp,run=run,seconds=meta['seconds'],base_unique=meta['unique'],valid=meta['valid'],charged=sum(int(z['slot']) for z in arm),receipts=len(b),logged=len(a),bad=sum(map(bad,a)),extra=sum(typ(z)=='index_high' for z in b),py_total=ttl(b,'cpu_s'),py_index=ttl([z for z in b if typ(z)=='index_high'],'cpu_s'),wall_index=ttl([z for z in b if typ(z)=='index_high'],'wall_s'),wall_exact=ttl(picked(b,bad),'wall_s'),wall_log=ttl(a,'wall_s')))
save(D/'cold.csv',cr)
pools=[]
for key,aa in groupby(sets['dev_six'],itemgetter('exp','run','pool')):
 a=list(aa);assert len(a)==6
 y=[z for z in a if executed(z)]
 assert sum(z['slot']=='1' for z in a)==3
 un=[z for z in a if z['slot']=='0' and z['native']=='1']
 for tag in ['old_cc_rank','index_high','exact','unit_log','native_logs','budget']:
  drop=picked(y,rules[tag])
  if not drop:continue
  spare=[z for z in un if not rules[tag](z) and z['sha'] not in {t['sha'] for t in y}]
  possible=len({z['sha'] for z in spare})
  pools.append(dict(exp=key[0],run=key[1],pool=key[2],rule=tag,drop=len(drop),alternatives=possible,optimistic_replacements=min(len(drop),possible)))
save(D/'six_pool_alternatives.csv',pools)
hist=defaultdict(list)
for z in rows(next(P.glob('P96_*/data/P96_historical_8100_results.csv'))):hist[z['input_sha256']].append(z)
assert sum(map(len,hist.values()))==8100
by=defaultdict(list)
for z in ex:by[z['sha']].append(z)
p104=list(rows(next(P.glob('P104_*/reports/P104_quarantined_geometry_pairs.csv'))))
src=[]; joins=[];obs=Counter()
for x in lines(R/'sources.jsonl'):
 r=x['row'];count=0
 for i,v in enumerate(x['views']):
  assert not hist[v['hash']]
  found=by[v['hash']]; count+=len(found)
  for z in found:joins.append(dict(group=r['group'],view=i,**z))
  if 'smith' in v:
   assert v['smith']==[1,1,1] and v['exact_scan']==(v['lattice']==1)
  obs[r['code'],v['flags'][0],v['flags'][1]]+=1
 pairs=[(z['first'],z['second']) for z in p104 if z['group']==r['group'] and z['status']=='DISTINCT']
 assert bool(pairs)==bool(int(r['historical_caution']))
 src.append(dict(**r,old_distinct=pairs,matched_b3=count,B3_impact=('view0:NUMERIC_FAILURE' if count else 'UNKNOWN'),cif_physical='UNKNOWN',float_only='NOT_DEMONSTRATED',native_log_changes=int(len(set(r['lattice_log']))>1)))
assert all(z['view']==0 and z['status']=='NUMERIC_FAILURE' for z in joins)
save(D/'attribution.csv',src);save(D/'source_matches.csv',joins)
print('source',obs)
print('cold',len(cr),[dict(sample=t,arms=len(a),seconds=ttl(a,'seconds'),unique=ttl(a,'base_unique'),zero_index=sum(z['extra']==0 for z in a),wall_index=ttl(a,'wall_index'),wall_exact=ttl(a,'wall_exact'),wall_log=ttl(a,'wall_log')) for t in ['dev_six','dev_fixed'] for a in [[z for z in cr if z['sample']==t]]])
print('spare',[(k,sum(z['drop'] for z in pools if z['rule']==k),sum(z['optimistic_replacements'] for z in pools if z['rule']==k)) for k in rules])
print('ex',Counter(r['status'] for r in ex))
print('flags',Counter((graph(r)['kind'],r['valid']) for r in na if logs(r)))
print('dead',Counter((z['cohort'],z['exp']) for z in na if graph(z)['impossible']=='1'))
print('distinct exec bad overlap',len(set(z['sha'] for z in ex if bad(z))&set(z['sha'] for z in ex if z['valid']=='1')))
print('roots',len(sets)-8)
