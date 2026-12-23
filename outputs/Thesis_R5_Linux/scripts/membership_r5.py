"""Check reduced compositions using the re-encoded atom declarations, not historical token identity."""
from pathlib import Path as P
import json,csv,collections,math,os,hashlib
U,A,E,T=[P(os.environ[k])for k in ('U','A','E','T')]
m=U/'manifests'
q=E/'innovation2-q09/data/D20000_reencoding_candidate_rows.json'
v=next(A.glob('P100*/manifests/vocabulary.json'))
print('sources',*[hashlib.sha256(x.read_bytes()).hexdigest()for x in [q,v,m/'target_source_membership.csv']])
vocab={i:s for s,i in json.loads(v.read_bytes()).items()}
def key(a):
 g=collections.Counter(a);d=math.gcd(*g.values())
 return ' '.join('%s:%s'%(s,n//d)for s,n in sorted(g.items()))
groups=collections.defaultdict(list)
rows=json.loads(q.read_bytes())
assert len(rows)==len({x['group'] for x in rows})==20000
for x in rows:
 assert len(x['ids'])==len(x['roles'])+1
 labels=[vocab[i]for i,r in zip(x['ids'][1:],x['roles']) if r==1]
 assert len(labels)==x['nodes'] and all(s.isalpha() and s[0].isupper() for s in labels),(x['group'],labels,x['nodes'],x['composition'])
 groups[key(labels)].append(x)
meta=list(csv.DictReader(open(m/'target_source_membership.csv')))
assert len(meta)==len(set(r['composition']for r in meta))==160
t={x['target_id']:x for tag in ['pilot','test'] for x in json.loads((m/f'{tag}_targets.json').read_bytes())}
for r in meta:
 y=t[r['target_id']]
 assert key(y['atom_symbols'])==r['composition']==y['composition']
 a=groups[r['composition']]
 r['D20000_composition_n']=len(a)
 r['same_energy_1e_6_n']=sum(abs(x['energy']-y['target'])<=1e-6 for x in a)
 assert (len(a)>0)==(r['exact_D20000']=='True'),r
with open('evidence/composition_exposure.csv','w')as f:
 w=csv.DictWriter(f,fieldnames=meta[0]);w.writeheader();w.writerows(meta)
print('source groups',len(groups))
for tag in ['pilot','test']:
 for g in 'AB':
  r=[x for x in meta if x['category']==g and x['panel']==tag]
  print(tag,g,len(r),'with overlap',[sum(x[k]>0 for x in r) for k in ['D20000_composition_n','same_energy_1e_6_n']])
print('PASS')
