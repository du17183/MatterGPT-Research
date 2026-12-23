from pathlib import Path
import json,sys,hashlib,csv
B=Path(__file__).resolve().parents[1];E=B.parent
sys.path.insert(0,str(E/'innovation2-cross-wave1/src'))
from seal_live import key,read
def h(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def items(b):
 for p in b.glob('config/*roster*.json'):
  rows=read(p)
  if isinstance(rows,list):
   for r in rows:
    if isinstance(r,dict) and r.get('raw'):yield key(r['raw'])
now=list(items(B))
assert len(now)==len(set(now))==80
prior=set(k for b in E.glob('innovation2-*') if b!=B for k in items(b))
print('rosters audit',len(now),len(prior),len(set(now)&prior))
assert not set(now)&prior
out=[]
for a in range(1,11):
 b=E/f'innovation2-batch{a:02d}'
 for n in sorted(b.glob('I??/algorithm.py')):
  files=[n,b/'raw'/(n.parent.name+'-cpu.json'),b/'raw'/(n.parent.name+'-cuda.json')]
  out.append(dict(method=b.name+'-'+n.parent.name,artifacts={str(p.relative_to(E)):h(p) for p in files if p.exists()}))
assert len(out)==200
reports={}
for pattern in ('innovation2-batch0[1-9]','innovation2-batch10','innovation2-wave4[89]','innovation2-i11-*'):
 for b in E.glob(pattern):
  for f in [*b.glob('*.md'),*b.glob('report/*.md'),*b.glob('src/*.py'),*b.glob('config/*protocol*'),*b.glob('raw/*blocks*json'),*b.glob('raw/*.csv')]:
   reports[str(f.relative_to(E))]=h(f)
(B/'history/extension.json').write_text(json.dumps(dict(rosters=len(prior),overlap=0,methods=out,reports=reports),indent=1))
print(len(out),len(reports))

