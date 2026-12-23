"""Match E3 classes across arms; no reconstruction. No comparison of pool-local numeric class labels."""
from common15 import *
from concurrent.futures import ProcessPoolExecutor
import warnings
warnings.filterwarnings('ignore')
sys.path.insert(0,str(next(P.glob('P65_*/src'))))
from reference65 import matcher,pair,Structure
cfg=read(K/'protocol.json')
def cardinality(x,y,allowed):
 def step(i,free):
  if i==len(x):return ()
  options=[step(i+1,free)]
  for v in sorted(free):
   if (x[i],v) in allowed:options.append(((x[i],v),)+step(i+1,free-{v}))
  return max(options,key=len)
 return step(0,set(y))
def match(arg):
 row,k=arg;b=int(row['block']);i=int(row['i'])
 ref=dict(block=b,k=k,seed=cfg['seeds'][k],i=i,target=row['target'],panel=row['panel'],group=row['group'],proxy=row['proxy'])
 m=matcher();receipts=[];totals=[];sets={}
 for arm in cfg['arms']:
  d=L/f'live-{b}-{k}-{arm}'/f'pool_{i:03d}'
  structs=defaultdict(list)
  if (d/'pools.json').exists():
   rs=read(d/'pools.json')[0]['rows']
   for j,x in enumerate(rs):
    if not x['valid']:continue
    p=d/f'draw-{j:03d}/p96/structures/0000.json'
    assert hashfile(p)==x['geom_sha']
    structs[x['e3']].append((j,x['geom_sha'],Structure.from_dict(read(p))))
   assert len(structs)==read(d/'pipeline_result.json')['pools'][0]['selected_unique']
  else:assert read(d/'evaluation_runtime.json')['status']=='NO_RECONSTRUCTED_CIF'
  sets[arm]=structs
 lhs=sets['A3']
 for arm,rhs in sets.items():
  if arm=='A3':continue
  above=set();maybe=set();one=err=0
  for a,xx in lhs.items():
   for c,yy in rhs.items():
    for j,s,u in xx:
     for h,z,v in yy:
      try:
       yes,asym=pair(m,u,v) if s!=z else (True,False)
       state='same' if yes else ('one_direction' if asym else 'different')
       if yes:above.add((a,c))
       if asym:one+=1;maybe.add((a,c))
      except (ValueError,RuntimeError,ArithmeticError,IndexError,TypeError) as ex:
       state=repr(ex);err+=1;maybe.add((a,c))
      receipts.append(dict(**ref,control=arm,left_slot=j,right_slot=h,left_e3=a,right_e3=c,left_sha=s,right_sha=z,decision=state))
  picked=cardinality(sorted(lhs),sorted(rhs),above)
  upper=cardinality(sorted(lhs),sorted(rhs),above|maybe)
  matches=len(picked)
  totals.append(dict(**ref,control=arm,pm=len(lhs),base=len(rhs),shared=matches,added=len(lhs)-matches,lost=len(rhs)-matches,net=len(lhs)-len(rhs),uncertain=len(upper)-matches,asym=one,errors=err,map=repr(picked)))
 return receipts,totals
if __name__=='__main__':
 alljobs=list(product(rows(F/'panel.csv'),[0,1]));details=[];tot=[]
 if '--smoke' in sys.argv:print(match(alljobs[0])[1][0]);exit()
 with ProcessPoolExecutor(6) as ex:
  for rec,t in ex.map(match,alljobs,chunksize=2):
   details.extend(rec);tot.extend(t)
 assert len(tot)==384
 dumpcsv(J/'e3_pairs.csv',details);dumpcsv(J/'e3_changes.csv',tot)
 for arm in ['A0','A1g','A2','A3m']:
  print(arm,{k:sum(r[k] for r in tot if r['control']==arm) for k in ('added','lost','shared','net','uncertain','asym','errors')})
