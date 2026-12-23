from bridge import begin,finish,batch,core,run_gfnff_helper
from pymatgen.core import Element
import sys,os,numpy as np,json,itertools,math,hashlib,collections
from pathlib import Path
D=Path('data/abi');C=Path('config');O=Path(os.environ['OLD']); G=Path(os.environ['G'])
def load(f):return json.load(open(f))
parser=core.SLICES(relax_model='none')
def sha(b):return hashlib.sha256(b).hexdigest()
def convert(dims):
 blocks=list(itertools.product(*map(range,dims)))
 pos={x:i for i,x in enumerate(blocks)}
 at=[Element.from_Z(int(z)).symbol for z in parser.atom_types];p=len(at)
 edges=[tuple(map(int,x)) for x in np.hstack([parser.edge_indices,parser.to_jimages])]
 nb=[[] for _ in range(p*len(blocks))]
 for j,(a,b,c) in enumerate(blocks):
  for v,w,dx,dy,dz in edges:
   target=pos.get((a+dx,b+dy,c+dz))
   if target is None:continue
   u=j*p+v; t=target*p+w
   nb[u].append(t);nb[t].append(u)
 tags=[i for i in range(len(nb)) if nb[i]]
 m={k:i+1 for i,k in enumerate(tags)}
 blk=np.zeros((20,len(tags)),dtype=int)
 for j,k in enumerate(tags):
  a=nb[k][:19];blk[19,j]=len(a);blk[:len(a),j]=[m[t] for t in a]
 txt=str(len(tags))+'\n'+' '.join(at[i%p] for i in tags)+'\n'+''.join(' '.join(map(str,row))+'\n' for row in blk)
 return txt,tags,sum(len(row)>19 for row in nb)
db=sys.argv[1]
seen={v['slot'] for p in [G/'raw/slot_check.json',O/'config/admission.json',O/'replication/config/admission.json'] for v in load(p) if 'slot' in v}
if db!='MP':seen.update(r['slot'] for r in load(C/'MP_admit.json') if 'slot' in r)
res=[]
for entry in load(C/(db+'.json')):
 parser.from_SLICES(entry['raw'],strategy=4,fix_duplicate_edge=True)
 for dims in [(2,2,2),(2,3,3),(3,3,3),(3,3,4),(4,4,4)]:
  B=math.prod(dims);uid=entry['id']+'_'+str(B)
  row={k:entry[k] for k in ['p','id','db','band']};row.update(B=B,uid=uid)
  res.append(row)
  nbf,tags,cut=convert(dims)
  if B==27:assert nbf==parser.get_nbf_blist()[0],uid
  row.update(n=len(tags),cut=cut,input=sha(nbf.encode()))
  print('begin',uid,len(tags),flush=True)
  f=D/(uid+'.bin');begin(0,f)
  try:run_gfnff_helper(nbf)
  except Exception as e:row.update(status='helper',why=str(e));continue
  finally:rec=finish()
  n,w,h,at,x,y=batch(f)
  assert n==len(tags)==rec['calls'] and w==42 and x[:,-1].max()<=40
  assert [Element.from_Z(int(z)).symbol for z in at]==nbf.splitlines()[1].split()
  sig=sha(x.tobytes())
  row.update(status='repeat' if sig in seen else 'keep',slot=sig,native=sha(y[:,1:].tobytes()),tags=tags)
  seen.add(sig)
  print('end',uid,row['status'],flush=True)
(C/(db+'_admit.json')).write_text(json.dumps(res))
print(collections.Counter(r['status'] for r in res))

