"""Final evaluation. Coordinates of the target enter here only."""
from common import *
from concurrent.futures import ProcessPoolExecutor
from pymatgen.core import Structure
from pymatgen.analysis.structure_matcher import StructureMatcher
from predict import source_info
import traceback
def job(q):
 target=read_cif(y[q],table)
 m=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=True,attempt_supercell=False)
 cache={};rows=[]
 for x in plans[q]:
  for name,pp in x['arms'].items():
   for rank in range(1,7):
    row=dict(size=x['size'],target=q,system_unseen=int(x['unseen_chemical_system']),formula=' '.join(f'{a}{b}' for a,b in y[q]['formula'].items()),arm=name,rank=rank)
    if rank>len(pp):
     rows.append(row|dict(key='',donor='',direct='',signature='',predicted_n='',forward=0,reverse=0,match=0,status='EMPTY'))
     continue
    c=pp[rank-1];t=library[c['donor']]
    assert t['formula']!=y[q]['formula']
    labels=c['labels'];ids=source_info(t)[4];elements=[labels[j] for j in ids]
    assert reduced(elements)==y[q]['formula']
    key=sha(json.dumps([q,c['donor'],elements]).encode())
    if key not in cache:
     st=Structure(t['lattice'],elements,t['xyz'])
     f=bool(m.fit(st,target));g=bool(m.fit(target,st))
     cache[key]=dict(key=key,donor=c['donor'],direct=int(c['direct']),signature=c['signature'],predicted_n=len(ids),forward=int(f),reverse=int(g),match=int(f and g),status='OK' if f==g else 'ONE_DIRECTION')
    rows.append(row|cache[key])
 return rows
if __name__=='__main__':
 for line in (C/'pre_evaluation.sha256').read_text().splitlines():
  dg,f=line.split();assert sha((B/f).read_bytes())==dg
 conf=check()
 y={a['id']:a for a in get(D/'target_identity.json')};table=source()
 query=get(D/'queries.json')
 assert all(y[a['id']]['formula']==a['formula'] for a in query)
 library={a['id']:a for a in get(D/'templates.json')};plans=defaultdict(list)
 for x in get(R/'proposals.json'):plans[x['id']].append(x)
 assert len(plans)==len(y)==256
 t=time.perf_counter()
 with ProcessPoolExecutor(8) as pool:
  rows=[r for block in pool.map(job,sorted(plans),chunksize=2) for r in block]
 emit(R/'matches.csv',rows)
 print('submitted slots',len(rows),'unique candidates',len({r['key']for r in rows if r['key']}),'wall',time.perf_counter()-t)
 for n in [1000,4000]:
  for m in list(plans[next(iter(plans))][0]['arms']):
   a=[r for r in rows if r['size']==n and r['arm']==m]
   print(n,m,[len({r['target'] for r in a if r['match'] and r['rank']<=k}) for k in [1,3,6]],Counter(r['status'] for r in a))
