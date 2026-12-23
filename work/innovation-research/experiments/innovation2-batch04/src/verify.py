"""Independent endpoint recovery. Doesn't call generation, B3 or evaluation proxies."""
from assess import *
import collections,os
sys.path.insert(0,str(E/'innovation2-graph-edit-wave41/src'))
from evaluate_development import match_job,c2,Graph
from periodic import key
def seal():
 seen=set()
 for n,r in rosters().items():
  p=B/f'config/roster-{n}.json'
  assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
  raw=read(p)
  g={key(x['raw']) for x in raw}
  assert len(g)==8 and seen.isdisjoint(g)
  seen.update(g)
 data=read(E/'innovation2-graph-edit-wave41/data/train.json')
 feat=set(read(A/'features.json')['ids'])
 train={key(v['slices']) for v in data if v['group'] in feat}
 assert len(train)==256 and seen.isdisjoint(train)
 y=read(A/'reliability.json')
 parts={k:{key(t['x']) for t in y if t['part']==k} for k in ['fit','cal','blind']}
 assert sum(map(len,parts.values()))==len(set().union(*parts.values()))
 assert all(seen.isdisjoint(q) and train.isdisjoint(q) for q in parts.values())
 save(A/'splits_audit.json',dict(train_and_val=len(train),reserved=len(seen),risk_groups={k:len(q) for k,q in parts.items()},overlap=0))
def verify():
 seal()
 stats={};out=[];comp=[]
 for block in rosters():
  for k in (0,1):
   for n in ['fixed','six','mle','ancestor','energy']+names:
    p=root(block,k,n)
    if not (p/'runtime.json').exists():continue
    sub=p.name
    file=A/'validation'/f'{sub}.json';file.parent.mkdir(exist_ok=True)
    if not file.exists():
     g=p.with_name(sub+'-generate')
     batch=[]
     for i in range(8):
      pool=p/f'pool_{i:03d}';queue=read(pool/'queue.json')
      ledger=g/f'proposal-ledger/{i:03d}.json'
      proposals=queue if n=='fixed' else read(ledger)['proposals']
      passes=[c2(t['slices'],True) for t in proposals if t['status']=='EOS']
      assert all(passes)
      graphs=[Graph.parse(t['slices']).quotient() for t in proposals if t['native_parse']]
      panel=read(pool/'pools.json')[0] if (pool/'pools.json').exists() else {'rows':[]}
      dist=[float(panel['distance'][a][b]) for a,x in enumerate(panel['rows']) for b,y in enumerate(panel['rows']) if b>a and x['valid'] and y['valid'] and isinstance(panel['distance'][a][b],(int,float)) and math.isfinite(panel['distance'][a][b])]
      detail=dict(n=n,block=block,k=k,i=i,c2=len(passes),proposals=len(proposals),graph_duplicates=len(graphs)-len(set(graphs)),distance=dist,versus={})
      for other in ['six','mle']:
       baseline=root(block,k,other)
       if n==other or not (baseline/'runtime.json').exists():continue
       a=match_job((block,k,i,other,n,baseline,p))
       detail['versus'][other]=a
      batch.append(detail)
     save(file,batch)
    out.extend(read(file))
 for n in ['fixed','six','mle','ancestor','energy']+names:
  rows=[a for a in out if a['n']==n and a['block'].startswith('dev')]
  if not rows:continue
  dist=[v for a in rows for v in a['distance']]
  t={key:sum(a[key] for a in rows) for key in ('proposals','c2','graph_duplicates')}
  for other in ['six','mle']:
   vals=[a['versus'][other] for a in rows if other in a['versus']]
   if not vals:continue
   for typ in ['novel','lost']:
    counts=collections.Counter(s for v in vals for s in v[typ].values())
    t[other+'_'+typ]=counts['NEW'];t[other+'_'+typ+'_unknown']=counts['UNKNOWN']
  stats[n]=dict(t,distance_n=len(dist),distance=st.mean(dist) if dist else None)
 save(A/'verified.json',stats)
 print('verified',len(out),'pools',sum(v['c2'] for v in stats.values()),'EOS')
if __name__=='__main__':verify()
