from pathlib import Path
import collections,json,math,zipfile,csv,hashlib,ast
from itertools import combinations
B=Path(__file__).resolve().parents[1];E=B.parent;A=B/'raw';C=B/'config';R=B/'results'
mf=E/'innovation2-multifidelity';external=mf/'raw/jarvis2025.zip'
def sh(x):return hashlib.sha256(x).hexdigest()
def key(e):
 k=collections.Counter(e);g=math.gcd(*k.values());return tuple((s,n//g)for s,n in sorted(k.items()))
def txt(k):return ''.join(s+str(v)for s,v in k)
def syskey(k):return '-'.join(dict(k))
def read(p):return json.loads(p.read_bytes())
def rows(p):return list(csv.DictReader(p.open()))
def save(p,d):p.write_text(json.dumps(d,indent=1,ensure_ascii=False,allow_nan=False)+'\n')
def emit(p,d):
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,list(d[0]));w.writeheader();w.writerows(d)
def source():
 assert sh(external.read_bytes())=='f9e0a3309f0000d5de1ec9e49c93963109ea45e63f451103f8f6595d2eabf7f5'
 with zipfile.ZipFile(external)as z:return json.load(z.open('jdft_3d-9-24-2025.json'))
def old():
 ex=read(E/'innovation2-batch15/data/excluded.json')
 ban={tuple(map(tuple,k))for k in ex['formula']};ids=set(ex['jid'])
 for r in rows(E/'innovation2-batch15/data/panel.csv'):ids.add(r['target'])
 for n in ('reference','dev','confirm','test','fresh','unused'):
  for r in rows(mf/'raw'/f'{n}.csv'):
   ban.add(ast.literal_eval(r['formula']));ids.add(r['id'])
 for r in rows(E/'innovation2-hnf-audit/raw/ext_sources.csv'):ids.add(r['jid'])
 for r in read(E/'innovation2-generalization-audit/raw/external_queries.json'):ids.add(r['id'])
 for r in rows(E/'innovation2-recovery-strain/raw/exclusion.csv'):ids.add(r['id'])
 for r in rows(E/'innovation2-recovery-strain/raw/reference.csv'):ids.add(r['id'])
 for r in read(E/'innovation2-batch16/raw/P116/targets.json'):ban.add(key(r['atom_symbols']))
 b=E/'innovation2-batch12/data/views.jsonl'
 assert sh(b.read_bytes())=='73c40cce324c4038eb26675a14d79d1eda738b5c78a3303710d38fcbd0f75206'
 mp={tuple(map(tuple,json.loads(x)['formula']))for x in b.open()}
 return ban|mp,ids,mp
def eligible(d):
 ban,ids,mp=old()
 ban.update(key(t['atoms']['elements'])for t in d if t['jid']in ids)
 sp={syskey(k)for k in mp}
 counts=collections.Counter(t['jid']for t in d)
 vocab=read(E/'innovation2-wave8/config/c2-snapshot.json')['elements']
 groups=collections.defaultdict(list)
 for r in d:
  e=r['atoms']['elements'];gap=r['optb88vdw_bandgap']
  if len(e)>20 or counts[r['jid']]!=1 or not set(e)<=set(vocab) or not isinstance(gap,(float,int)) or not math.isfinite(gap) or gap<0:continue
  assert r['func']=='OptB88vdW'
  groups[key(e)].append(r)
 return groups,ban,sp
if __name__=='__main__':
 d=source();g,b,sp=eligible(d);cnt=collections.Counter()
 for name,filter0 in [('any',lambda k:True),('fresh',lambda k:k not in b),('fresh_el',lambda k:k not in b and syskey(k)not in sp)]:
  z={k:v for k,v in g.items() if len(v)>1 and filter0(k)}
  s={k:v for k,v in z.items() if len({r['crys'] for r in v})<len(v)}
  print(name,len(z),sum(map(len,z.values())),len(s),sum(map(len,s.values())),len({syskey(k) for k in s}))
 print('banned',len(b))
 print('crys',collections.Counter(t['crys']for t in d).most_common(10))
 print('fields',d[20]['atoms']['cartesian'],d[20]['crys'],d[20]['spg_number'])
