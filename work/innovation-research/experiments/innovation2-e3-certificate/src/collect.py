from base import *
def main(stage):
 check(C/'plan.sha256')
 from pymatgen.analysis.structure_matcher import StructureMatcher
 import importlib.metadata as im
 tasks=[];st={};ledger=[];sp=[]
 def pool(path):
  if not(path/'pools.json').exists():
   ep=load(path/'evaluation/work/endpoint_records.json')
   assert not any(x['geometry']['valid']for x in ep)
   result=ep[0]['target_id'];out=[]
  else:
   r=load(path/'pools.json')[0];out=[];result=r['target_id']
   for i,x in enumerate(r['rows']):
    if not x['valid']:continue
    f=path/f'draw-{i:03d}/p96/structures/0000.json'
    h=sha(f.read_bytes());assert h==x['geom_sha']
    st[h]=load(f);out.append((i,h))
    ledger.append(dict(target=result,slot=i,geom=h,path=str(f.relative_to(E))))
  sp.append(dict(target=result,path=str(path.relative_to(E)),valid=len(out)))
  return result,out
 if stage=='q01':
  for j,file in enumerate(sorted((a/'raw').glob('block-?/pool_*/queue.json'))):
   t,pp=pool(file.parent)
   for (i,h),(k,v) in itertools.combinations(pp,2):tasks.append(dict(target=t,seed=load(file)[0]['sampling_seed'] if 'sampling_seed'in load(file)[0] else file.parents[1].name,arm='within',i=i,j=k,a=h,b=v))
  assert len(sp)==64
 elif stage=='b14':
  for b,k,i in itertools.product(range(3),range(2),range(8)):
   path=lambda arm:d/'raw'/f'live-{b}-{k}-{arm}'/f'pool_{i:03d}'
   t,x=pool(path('A3'))
   for arm in ['A0','A1g','A2','A3m']:
    target,y=pool(path(arm));assert target==t
    for (u,h),(j,v) in itertools.product(x,y):tasks.append(dict(target=t,seed=[14031,14047][k],arm=arm,i=u,j=j,a=h,b=v))
  assert len(sp)==240
 elif stage=='b15':
  assert load(R/'pilot_gate.json')['open']
  for r in read(q/'results/e3_pairs.csv'):
   for side,arm in [('left','A3'),('right',r['control'])]:
    idx=int(r[side+'_slot']);f=q/'raw'/f"live-{r['block']}-{r['k']}-{arm}"/f"pool_{int(r['i']):03d}"/f"draw-{idx:03d}/p96/structures/0000.json"
    h=sha(f.read_bytes());assert h==r[side+'_sha'];st[h]=load(f)
    ledger.append(dict(target=r['target'],slot=idx,geom=h,path=str(f.relative_to(E))))
   tasks.append(dict(target=r['target'],seed=int(r['seed']),arm=r['control'],i=int(r['left_slot']),j=int(r['right_slot']),a=r['left_sha'],b=r['right_sha'],truth=r['decision']))
  assert not set(grouped(tasks))&set(grouped(load(files('b14')[0])))
 else:raise ValueError(stage)
 ids,prs=unique(tasks);st={i:st[i] for i in ids}
 ta,fp=files(stage);save(ta,tasks);save(fp,st);emit(D/(stage+'_provenance.csv'),ledger)
 if sp:emit(D/(stage+'_pool_sizes.csv'),sp)
 print(stage,len(tasks),'pair rows',len(ids),'active structures',len(prs),'nonidentity unordered jobs',len(grouped(tasks)),'active targets')
 if stage=='b14':
  rows=[]
  for r in read(q/'results/blocks.csv'):
   # d4 is sum of time used by per-pool evaluation (not cross-arm comparison)
   d4=float(r['d4']);cold=float(r['cold'])
   rows.append(dict(arm=r['arm'],block=r['block'],seed=r['seed'],cold=cold,d4=d4,share_pct=d4/cold*100,optimistic_pct=100*d4/(cold-d4)))
  emit(R/'system_context.csv',rows)
  save(D/'runtime.json',dict(python=sys.version,versions={m:im.version(m)for m in ['numpy','scipy','pymatgen']},matcher_sha=sha(Path(inspect.getfile(StructureMatcher)).read_bytes()),system=sha((q/'results/blocks.csv').read_bytes())))
if __name__=='__main__':main(sys.argv[1])
