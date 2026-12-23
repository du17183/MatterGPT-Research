from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,os,random,json,csv
B=Path(__file__).resolve().parents[1];E=B.parent;Q=E/'innovation2-q09'
sys.path.insert(0,str(E/'innovation2-graph-edit-wave41/src'))
from periodic import Graph,read,save,STOI,ITOS,SHIFT,c2,orient,reverse,key,native,SYSTEMS
from build_dataset import historic_exposure
def H(x):return sha256(x).hexdigest()
def unpack(x):
 return ' '.join(ITOS[i] for i in x[1:-1])
def signed(g,p):
 # pull every labelled voltage back into original vertex numbering
 out=Counter()
 for a,b,i in g.edges:
  t=tuple(' -o+'.index(c)-2 for c in SHIFT[i])
  out[min((p[a],p[b],t),(p[b],p[a],tuple(-v for v in t)))]+=1
 return out
def variant(g,rng):
 # stabilizer of the external prompt, including source 0
 p=list(range(len(g.nodes)))
 for typ in sorted(set(g.nodes)):
  old=[i for i,n in enumerate(g.nodes) if i and n==typ]
  for a,b in zip(old,rng.sample(old,len(old))):p[a]=b
 z=[(p[a],p[b],t) for a,b,t in g.edges]
 first=rng.choice([i for i,(a,b,t) in enumerate(z) if a==0])
 head=z.pop(first);rng.shuffle(z)
 out=[head];flips=0
 for a,b,t in z:
  if rng.getrandbits(1):
   a,b,t=b,a,SHIFT.index(reverse(SHIFT[t]));flips+=1
  out.append((a,b,t))
 alt=Graph(g.header,g.nodes,tuple(out))
 return alt.slices(),p,flips
def check(g,h,p):
 assert h.header==g.header and h.nodes==g.nodes and h.edges[0][0]==g.edges[0][0]==0
 assert sorted(p)==list(range(len(g.nodes))) and p[0]==0
 assert all(g.nodes[i]==h.nodes[j] for i,j in enumerate(p))
 inv=[p.index(i) for i in range(len(p))]
 assert signed(g,range(len(p)))==signed(h,inv)
def job(r):
 z=r['reencoded'];x=z['ids']; text=unpack(x); g=Graph.parse(text)
 assert g.slices()==text and x[0]==40 and x[-1]==39
 ans={k:r[k] for k in ('group','cif_sha256','source_row','material','energy','band_gap')}
 ans.update(system=z['system'],z0=z['z0'],formula=key(text),nodes=len(g.nodes),prompt=len(g.header)+len(g.nodes)+2,views=[x],witness=[],multi=len(set((min(a,b),max(a,b)) for a,b,_ in g.edges))<len(g.edges))
 assert ans['system'] in SYSTEMS
 if g.edges[0][0]!=0:ans['skip']='not_source_0';return ans
 if not c2(text) or not native(text):ans['skip']='source_failed';return ans
 rng=random.Random('B12-views-1214-'+r['group'])
 for _ in range(12):
  t,p,flips=variant(g,rng)
  y=[40]+[STOI[v] for v in t.split()]+[39]
  if y in ans['views']:continue
  assert y[:ans['prompt']]==x[:ans['prompt']] and len(y)==len(x)
  check(g,Graph.parse(unpack(y)),p)
  if not c2(t) or not native(t):continue
  ans['views'].append(y);ans['witness'].append(dict(old_to_new=p,reversed=flips))
  if len(ans['views'])==3:break
 if len(ans['views'])!=3:ans['skip']='short_set'
 return ans
def askey(r):return tuple(map(tuple,r['formula']))
def main():
 assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
 public=Q/'data/mp20-public-train.csv'
 assert H(public.read_bytes())=='133bab58dba02d316f9f91174839f17802dce648be4e8659d1a42b32b97fa01d'
 rows=read(Q/'raw/recovery.json')['rows']
 with public.open() as f:src=list(csv.DictReader(f))
 assert len(set(r['group'] for r in rows))==len(rows)==20000
 for r in rows:
  s=src[int(r['source_row'].split(':')[-1])]
  assert s['material_id']==r['material'] and H(s['cif'].encode())==r['cif_sha256']
  assert (float(s['formation_energy_per_atom']),float(s['band_gap']))==(r['energy'],r['band_gap'])
 out=B/'data/views.jsonl'
 with out.open('w') as f,ProcessPoolExecutor(max_workers=10) as pool:
  for i,r in enumerate(pool.map(job,rows,chunksize=32)):
   print(json.dumps(r,separators=(',',':')),file=f)
   if i%2000==1999: print('verified',i+1,flush=True)
 split()
def split():
 rows=list(map(json.loads,(B/'data/views.jsonl').open()))
 past=set().union(*(v for k,v in historic_exposure().items() if B.name not in k))
 priorlist=[r for f in B.glob('config/roster-*.json') for r in read(f)]
 trials={key(r['raw']) for r in priorlist}
 assert len(trials)==72 and trials.isdisjoint(past|{askey(r) for r in rows})
 by=defaultdict(list)
 for i,r in enumerate(rows):
  if 'skip' not in r and askey(r) not in past and len(askey(r))>=2:by[askey(r)].append(i)
 rng=random.Random(12142026)
 order=[rng.choice(l) for l in by.values()];rng.shuffle(order)
 assert len(order)>=4512,len(order)
 part={'train1k':order[:1000],'train4k':order[:4000],'validation':order[4000:4256],'unopened_mp':order[4256:4512]}
 sel=order[:4512]
 assert len({askey(rows[i]) for i in sel})==len(sel)
 for k in ['z0','cif_sha256','material']:
  assert len({rows[i][k] for i in sel})==len(sel),k
 assert len({tuple(x) for i in sel for x in rows[i]['views']})==len(sel)*3
 save(B/'data/split.json',part)
 stat=dict(n=len(rows),eligible=len(by),excluded_history=len(past),sets=Counter(r.get('skip','complete') for r in rows),total_passed_views=sum(len(r['views']) for r in rows if 'skip' not in r),nonidentity=sum(w['old_to_new']!=list(range(r['nodes'])) for r in rows for w in r['witness']),reversals=sum(w['reversed'] for r in rows for w in r['witness']),multiedge=sum(r['multi'] for r in rows),test_separate=len(trials),overlap=0)
 save(B/'data/data_summary.json',stat);print(stat)
if __name__=='__main__': main() if len(sys.argv)==1 else split()
