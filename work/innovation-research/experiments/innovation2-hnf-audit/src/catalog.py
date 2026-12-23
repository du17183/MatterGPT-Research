"""Freeze eligibility from prior manifests and formula-only metadata. No scorer import."""
import ast,csv,json,zipfile,hashlib,math,collections,itertools,os
from pathlib import Path
B=Path(__file__).resolve().parents[1]
E=Path(os.environ.get('EXPDIR',B.parent))
def j(p):return json.loads(p.read_bytes())
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
def sha(x):return hashlib.sha256(x).hexdigest()
def formula(seq):
 z=collections.Counter(seq);g=math.gcd(*z.values());return tuple((s,z[s]//g)for s in sorted(z))
def systems():
 b=E/'innovation2-batch15/data';r=j(b/'excluded.json');ban=set(r['jid'])
 banf={tuple(sorted(map(tuple,v))) for v in r['formula']}
 for v in rows(b/'panel.csv'):ban.add(v['target']);banf.add(tuple(sorted(ast.literal_eval(v['formula']))))
 for v in j(E/'innovation2-batch16/raw/P116/targets.json'):banf.add(formula(v['atom_symbols']))
 for v in j(E/'innovation2-generalization-audit/raw/external_queries.json'):
  ban.add(v['id']);banf.add(tuple(sorted(v['formula'].items())))
 for p in (B/'raw').glob('*_tasks.json'):
  if p.name.startswith(('b14','q01')):ban.update(t['target']for t in j(p))
 for p in (E/'innovation2-q01-oracle/raw').glob('block-?/pool_*/queue.json'):ban.add(j(p)[0]['target_id'])
 # Protect the reserved MP cohort and already evaluated chemical systems
 sysset={tuple(sorted(dict(ast.literal_eval(z['formula'])))) for z in rows(E/'innovation2-batch14/data/clean.csv') if z['split']!='unused'}
 sysset.update(tuple(sorted(v['formula']))for v in j(E/'innovation2-generalization-audit/raw/external_queries.json'))
 z=E/'innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip'
 assert sha(z.read_bytes())=='03e5af365067117d97c73b83fc74b86f79cdba4cc592b346f5aa2209a24c3925'
 with zipfile.ZipFile(z) as x, x.open('jdft_3d-8-18-2021.json') as r:dataset=json.load(r)
 for v in dataset:
  if v['jid'] in ban:banf.add(formula(v['atoms']['elements']))
  if v["jid"] in cohortids:sysset.add(tuple(sorted(set(v['atoms']['elements']))))
 groups=collections.defaultdict(list)
 for v in dataset:
  els=v['atoms']['elements'];f=formula(els)
  if v['jid'] in ban or f in banf or tuple(dict(f)) in sysset:continue
  if 2<=len(f)<=6 and 2<=len(els)<=64:groups[f].append(v)
 return groups,dict(archive_rows=len(dataset),excluded_id=len(ban),excluded_formula=len(banf),excluded_system=len(sysset),groups=len(groups))
cohort=[t for name in ['b14','q01'] for t in j(B/'raw'/f'{name}_tasks.json')]+rows(E/'innovation2-batch15/data/panel.csv') if (E/'innovation2-batch15/data/panel.csv').exists() else []
cohortids={t["target"]for t in cohort}
if __name__=='__main__':
 groups,md=systems()
 print(md)
 c=collections.Counter(len(g)for g in groups.values());print(c.most_common(16))
 print('groups',sum(v for k,v in c.items()if k>=2),'multiphase rows',sum(k*v for k,v in c.items()if k>=2),'pairs',sum(k*(k-1)//2*v for k,v in c.items()),'max',max(c))
 print('multi systems',len(set(tuple(dict(f))for f,g in groups.items() if len(g)>=2)))
