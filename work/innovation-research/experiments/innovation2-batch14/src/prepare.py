from paths14 import *
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout,redirect_stderr
import random,io,warnings,logging
warnings.filterwarnings('ignore')
sys.path.insert(0,str(E/'innovation2-wave8/src'))
from grammar_snapshot import original
g,_=original(E.parent,REF)
sys.path.insert(0,str(E/'innovation2-graph-edit-wave41/src'))
from periodic import c2,key
from pymatgen.core import Element
def convert(x):
 i,r=x;s=txt(r['views'][0]);head,atoms,codes,orig=encode(s)
 for ids,p in zip(r['views'][1:],r['witness'],strict=True):
  f=p['old_to_new'];assert encode(txt(ids),[f.index(t) for t in range(len(f))])[:3]==(head,atoms,codes)
 assert sorted(norm(v,u,26-j) for u,v,j in orig)==sorted(orig)
 perm=list(range(len(atoms)));random.Random(i+14001).shuffle(perm)
 _,_,_,randomized=encode(s,perm)
 assert sorted(norm(perm.index(u),perm.index(v),j) for u,v,j in randomized)==sorted(orig)
 h,a,z,e=encode(s,order_atoms(atoms));st=decode(h,a,z);packed=np.asarray(z,dtype=np.int64)
 bits=(packed[:,None]>>np.arange(27))&1
 assert np.array_equal(bits@(1<<np.arange(27)),packed)
 assert encode(st)[:3]==(h,a,z) and sum(map(int.bit_count,z))==len(e)
 assert c2(st)
 with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
  ok=g.native(st)
 assert ok
 return (h,a,z,dict(row=i,group=r['group'],material=r['material'],formula=str(key(' '.join(a))),z0=r['z0'],source=r['source_row'],cif_sha=r['cif_sha256'],text_sha=sha(s),canonical_sha=sha(st),nodes=len(a),edges=len(e),self_edges=sum(u==v for u,v,j in e),multi=sum(v.bit_count()>1 for v in z),max_multiplicity=max(map(int.bit_count,z)),phase=r['system'],energy=r['energy'],gap=r['band_gap']))
if __name__=='__main__':
 logging.disable(logging.CRITICAL)
 save(C/'order.json',{x:float(Element(x).X) if np.isfinite(Element(x).X) else 1000. for x in sorted(EL)})
 iso={r['group'] for r in rows(H/'data/attribution.csv')}
 data=[(i,r) for i,r in enumerate(map(json.loads,(T/'data/views.jsonl').open())) if r['group'] not in iso]
 assert len(data)==19229
 sp=read(T/'data/clean_reserve.json')
 split={i:t for t in ['train4k','validation','unopened_mp'] for i in sp[t]}
 assert len(split)==4512
 groups={};manifest=[];train=[];val=[];voc=defaultdict(set);c=Counter();oov=Counter();head_stats=defaultdict(Counter)
 with ProcessPoolExecutor(10) as pool:
  for h,a,z,r in pool.map(convert,data,chunksize=20):
   t=split.get(r['row'],'unused');r['split']=t;manifest.append(r)
   if t!='unused':
    for k in ['group','formula','z0','cif_sha','material']:
     assert groups.setdefault((k,r[k]),t)==t
   if t in ['train4k','validation']:
    (train if t=='train4k' else val).append(([ST[u] for u in a],z,r['energy'],PHASES.index(r['phase'])))
   if t=='train4k':
    voc['groups'].update(z);voc['nodes'].update(a)
    for ix in [str(sorted(Counter(a).values())),str(len(a)),'fallback']:head_stats[ix][(' '.join(h),r['phase'])]+=1
   c.update(dict(n=1,multi_graph=int(r['multi']>0),self_graph=int(r['self_edges']>0),edges=r['edges'],multi_groups=r['multi'],self_edges=r['self_edges']))
   if len(manifest)%3000==0:print(len(manifest),c)
 save(C/'headers.json',{i:k.most_common(1)[0][0] for i,k in head_stats.items()})
 for (_,r),m in zip(data,manifest):
  if m['split']=='validation':
   z=encode(txt(r['views'][0]),order_atoms(encode(txt(r['views'][0]))[1]))[2]
   oov.update(dict(active=sum(x!=0 for x in z),unknown=sum(x not in voc['groups'] for x in z),affected=int(any(x not in voc['groups'] for x in z))))
 dumpcsv(D/'clean.csv',manifest)
 assert len(train)==4000 and len(val)==256
 z=train+val;node=np.zeros((len(z),20),dtype=np.int16);graph=np.zeros((len(z),210),dtype=np.int32)
 for i,(a,x,_,_) in enumerate(z):node[i,:len(a)]=a;graph[i,:len(x)]=x
 np.savez_compressed(D/'samples.npz',nodes=node,codes=graph,energy=np.array([x[2] for x in z],np.float32),phase=np.array([x[3] for x in z]))
 save(D/'dataset.json',dict(counts=c,views=len(data)*3,quarantine=len(iso),splits=Counter(x['split'] for x in manifest),train_types=sorted(voc['nodes']),train_groups=len(voc['groups']),val_naive_oov=oov,nodes_minmax=[min(x['nodes'] for x in manifest),max(x['nodes'] for x in manifest)],edges_minmax=[min(x['edges'] for x in manifest),max(x['edges'] for x in manifest)],max_mult=max(x['max_multiplicity'] for x in manifest),overlap=0))
 print(read(D/'dataset.json'))
