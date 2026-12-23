from common import *
from concurrent.futures import ProcessPoolExecutor
import predict
from panel import jar
from pymatgen.core import Structure
from pymatgen.analysis.structure_matcher import StructureMatcher
def shortlist(q):
 f=q['formula'];els=sorted(f)
 # The decision for each arm is computed only from its frozen reference ID set. Identical operations shared across arms.
 z=sorted(a for t in groups[key(f)] for a in predict.direct(t,els,f))
 results={}
 for m,observed in states.items():
  opts=(a for a in z if a[2] in observed)
  winners=predict.select(opts)
  results[m]=[predict.serialize(o) for o in winners]
 return dict(id=q['id'],arms=results)
def evaluate(t):
 a=queries[t['id']];raw=y[t['id']]
 assert reduced(raw['elements'])==a['formula']
 target=Structure(raw['lattice_mat'],raw['elements'],raw['coords'],coords_are_cartesian=raw['cartesian'])
 m=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=True,attempt_supercell=False)
 out=[];cache={}
 for name,plans in t['arms'].items():
  for i in range(6):
   record=dict(target=t['id'],arm=name,rank=i+1)
   if i>=len(plans):
    out.append(record|dict(key='',donor='',forward=0,reverse=0,hit=0,status='EMPTY'));continue
   c=plans[i];idx=c['donor'];src=library[idx]
   assert idx in states[name]
   labels=[c['labels'][j] for j in predict.byid[idx][4]]
   assert reduced(labels)==a['formula'] and set(src['formula'])!=set(a['formula'])
   h=sha(json.dumps([t['id'],idx,labels]).encode())
   if h not in cache:
    p=Structure(src['lattice'],labels,src['xyz'])
    left=bool(m.fit(p,target));right=bool(m.fit(target,p))
    cache[h]=dict(key=h,donor=idx,forward=int(left),reverse=int(right),hit=int(left and right),status='OK' if left==right else 'ONE_DIRECTION')
   out.append(record|cache[h])
 return out
if __name__=='__main__':
 for row in (C/'bank.sha256').read_text().splitlines():
  dg,f=row.split();assert sha((B/f).read_bytes())==dg
 states={k:set(v) for k,v in get(R/'acquired.json').items()}
 library={t['id']:t for t in get(D/'templates.json')}
 queries={q['id']:q for q in get(D/'external_queries.json')}
 predict.byid={t['id']:predict.source_info(t) for t in library.values()}
 if sys.argv[1]=='shortlist':
  matrix=get(D/'chemical_cost.json');predict.cost={(x,y):d for x in matrix for y,d in zip(matrix,matrix[x],strict=True)}
  groups=defaultdict(list)
  for t in predict.byid.values():groups[key(t[-1])].append(t)
  with ProcessPoolExecutor(8) as pool:
   a=list(pool.map(shortlist,queries.values(),chunksize=6))
  save(R/'external_shortlist.json',a)
  print('Frozen B1 shortlists',len(a),len(states))
 elif sys.argv[1]=='score':
  for row in (C/'external.sha256').read_text().splitlines():
   dg,f=row.split();assert sha((B/f).read_bytes())==dg
  data,h=jar()
  assert h==get(D/'external_exclusion.json')['jar_sha']
  y={r['jid']:r['atoms'] for r in data if r['jid'] in queries}
  assert len(y)==len(queries)==512
  a=get(R/'external_shortlist.json')
  t0=time.perf_counter()
  with ProcessPoolExecutor(8) as pool:
   records=[v for z in pool.map(evaluate,a,chunksize=3) for v in z]
  emit(R/'external_matches.csv',records)
  print('slots',len(records),'seconds',time.perf_counter()-t0,'unique 3D assignments',len({x['key'] for x in records if x['key']}))
  for m in states:
   z=[x for x in records if x['arm']==m]
   print(m,[len({x['target']for x in z if x['rank']<=k and x['hit']}) for k in [1,3,6]],Counter(x['status'] for x in z))
 else:raise ValueError('shortlist or score')
