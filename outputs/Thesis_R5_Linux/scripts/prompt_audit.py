"""Read-only verification of source → primitive input → SG prefix → recorded paired arms. No ML evaluation."""
from pathlib import Path as P
import json,csv,os,hashlib,collections,math,inspect
from importlib.metadata import version
import numpy as np
from pymatgen.core import Structure,Element
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer as SA
from slices.core import SLICES
from slices.utils_wyckoff import get_space_group_num_from_letter_enc as decode,get_tokenized_enc as code
A,U,T,V=[P(os.environ[k]) for k in ('A','U','T','V')]
def digest(b):return hashlib.sha256(b).hexdigest()
def read(f):return json.loads(f.read_text())
def dump(f,z):
 with open('evidence/'+f+'.csv','w') as h:
  w=csv.DictWriter(h,fieldnames=z[0]);w.writeheader();w.writerows(z)
def file(f):return digest(f.read_bytes())
v=next(A.glob('P100*/manifests/vocabulary.json'))
assert file(v)==read(T/'config/lock.json')['config']['service']['vocabulary_sha256']
voc=read(v); dec={i:w for w,i in voc.items()};assert len(dec)==183
meta=read(U/'manifests/test_targets.json');targets={x['target_id']:x for x in meta}
specs={x['request_id']:x for x in read(U/'manifests/test_requests.json')}
pools=read(U/'data/test/pools.json');res={x['id']:x for pool in pools for x in pool['rows']}
gen={x['record_id']:x for x in read(U/'data/test/generated.json')}
assert len(targets)==len(set(x['composition']for x in meta))==128 and len(specs)==3072 and len(res)==len(gen)==6144 and res.keys()==gen.keys()
assert all(file(T/'raw/P116/data/test'/f)==file(U/'data/test'/f) for f in ['generated.json','pools.json'])
src={};info=[]
for f in sorted(set(m['source_file']for m in meta)):
 dat=U/f
 for r in read(dat)['data']:src[f,r['id']]=r
model=SLICES(graph_method='econnn',relax_model='none')
for t,m in sorted(targets.items()):
 f=m['source_file']; row=src[f,t]; a=row['attributes']
 assert m['source_snapshot_sha256']==file(U/f) and digest(json.dumps(row,sort_keys=True,ensure_ascii=False).encode())==m['source_row_sha256']
 assert float(a['_alexandria_band_gap'])==m['reference_gap'] and float(a['_alexandria_formation_energy_per_atom'])==m['target']
 assert file(U/m['reference_cif'])==m['cif_sha256']
 assert all(len(e['chemical_symbols'])==1 and e['concentration']==[1.]for e in a['species'])
 sp={e['name']:e['chemical_symbols'][0] for e in a['species']}
 original=[sp[e]for e in a['species_at_sites']]
 st=Structure(a['lattice_vectors'],original,a['cartesian_site_positions'],coords_are_cartesian=True).get_primitive_structure()
 sg=SA(st);sys=SA(st,symprec=.1);atoms,edges,imgs,sgid=model.structure2crystal_graph_rep(st)
 labels=[Element.from_Z(i).symbol for i in atoms]
 seq=model.get_slices_by_strategy(4,labels,edges,imgs,sgid).strip()
 p=[dec[i]for i in m['prompt']];n=len(m['atom_symbols']);prefix=p[:-n-1]
 group=decode(''.join(prefix))
 assert code(group).split()==prefix and p[-n-1:-1]==m['atom_symbols'] and p[-1]=='0'
 assert m['prompt_sha256']==digest(('P111|prompt|'+'|'.join(map(str,m['prompt']))).encode())
 mult=math.gcd(*collections.Counter(m['atom_symbols']).values())
 rec=dict(id=t,category=m['category'],source=f,sites=a['nsites'],n=n,reduced_units=mult,raw_order=' '.join(original),declarations=' '.join(m['atom_symbols']),
  sg=group,sg_001=sg.get_space_group_number(),sg_010=sys.get_space_group_number(),sg_symbol=sg.get_space_group_symbol(),system=m['system'],system_001=sg.get_crystal_system(),
  prefix=' '.join(prefix),sg_tokens=len(prefix),prompt_len=len(p),prompt_ids=' '.join(map(str,m['prompt'])),ref_first=int(edges[0][0]),
  group_ok=group==sgid,system_ok=sys.get_crystal_system()==m['system'],order_ok=labels==m['atom_symbols'],prefix_ok=seq.split()[:len(p)-1]+['0']==p,full_hash_ok=digest(seq.encode())==m['reference_slices_sha256'],
  eform=m['target'],gap=m['reference_gap'],prompt_sha=m['prompt_sha256'],row_sha=m['source_row_sha256'],reference_sha=m['reference_slices_sha256'])
 if t=='agm001000085':print(rec)
 info.append(rec)
dump('prompt_targets',info)
print('versions',[(q,version(q)) for q in ['numpy','pymatgen','spglib']],inspect.signature(SA))
for k in ('group_ok','system_ok','order_ok','prefix_ok','full_hash_ok','ref_first','category','system','sg_tokens','n','reduced_units'):
 print(k,collections.Counter(r[k]for r in info))
print('unique SGs',len({r['sg']for r in info}),'prompt range',min(r['prompt_len'] for r in info),max(r['prompt_len'] for r in info))
for a,b in [('sg','sg_010'),('system','system_001'),('sites','n'),('raw_order','declarations')]:
 print(a,b,'differ',sum(r[a]!=r[b]for r in info))
audit=[]
for rid,q in sorted(specs.items()):
 m=targets[q['target_id']]
 assert q['prompt']==m['prompt'] and q['target_system']==m['system'] and q['atom_symbols']==m['atom_symbols']
 assert q['condition']=={'formation_energy_per_atom':m['target']} and q['reference_gap']==m['reference_gap']
 arms=[gen[k+':'+rid]for k in ['C0','C2']]
 for x in arms:
  assert all(q[k]==x[k] for k in q),rid
  assert x['token_ids'][:len(q['prompt'])]==q['prompt']
  z=res[x['record_id']]
  assert z['target_id']==m['target_id'] and z['reference_gap']==m['reference_gap'] and z['target']==m['target']
 assert arms[0]['rng_stream_id']==arms[1]['rng_stream_id']
 audit.append(dict(request=rid,target=m['target_id'],seed=q['training_seed'],draw=q['draw_index'],prompt_sha=m['prompt_sha256'],tape_sha=q['tape_sha256'],both_prefixes_verified=1,raw=int(res['C0:'+rid]['valid']),constrained=int(res['C2:'+rid]['valid'])))
dump('prompt_pairs',audit)
assert set(collections.Counter(r['target']for r in audit).values())=={24}
print('fields/prefix/target/condition/gap join PASS',len(audit),len(gen),'pools',len(pools))
assert all(x[k]for x in info for k in ('group_ok','system_ok','order_ok','prefix_ok'))
print('PASS')
