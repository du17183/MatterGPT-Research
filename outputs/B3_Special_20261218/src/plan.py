import json,random,hashlib,re,os,ast,csv
from pathlib import Path
E=Path(os.environ['E']);F=Path(os.environ['W46']);C=Path("config")
def key(t):return tuple(sorted((str(a),int(b)) for a,b in t))
def read(f):return json.loads(f.read_text())
old=read(F/'config/candidate-order.json')
excluded={key(t) for t in read(F/'config/prior.json')}
ids={f.name for f in (F/'raw/admission').iterdir()}
for r in csv.DictReader((E/'innovation2-batch14/data/clean.csv').open()):excluded.add(key(ast.literal_eval(r['formula'])))
def scan(x):
 if isinstance(x,dict):
  if isinstance(x.get('formula'),list):
   try:excluded.add(key(x['formula']))
   except:pass
  for v in x.values():scan(v)
 if isinstance(x,list):
  for v in x:scan(v)
files=[]
for folder in E.glob('innovation2-*'):
 for path in list((folder/'config').glob('*.json'))+list((folder/'results').glob('*.csv')):
  if path.stat().st_size>20e6 or any(k in path.name for k in ('candidate-order','prior.json','exclusion','history')):continue
  s=path.read_text(errors='ignore');ids.update(re.findall('JVASP-[0-9]+',s))
  if path.suffix=='.json' and '"formula"' in s:scan(json.loads(s))
  files.append(str(path.relative_to(E)))
out=[]
for b,(low,hi) in zip("SML",[(3,5),(7,10),(12,18)]):
 valid=[x for x in old[b] if x['id'] not in ids and key(x['formula']) not in excluded and low<=next(i for i,u in enumerate(x['raw'].split()) if u.isdecimal())-9<=hi]
 print(b,len(valid));assert len(valid)>=4
 for row in valid[:4]:
  out.append(row|dict(raw=' '.join(row['raw'].split())))
assert len({key(r['formula']) for r in out})==12
rng=random.Random(181260)
plan=[]
for rep in range(3):
 order=list(range(12));rng.shuffle(order)
 for i in order:
  for p in (['native','hard'] if (i//2+rep)%2 else ['hard','native']):
   for a in ('BT' if (i+rep+(p=='hard'))%2 else 'TB'):
    plan.append(dict(i=i,rep=rep,protocol=p,arm=a))
for name,v in [('roster',out),('order',plan),('exclusion',dict(files=sorted(files),excluded_formulas=len(excluded),excluded_ids=len(ids)))]:
 (C/(name+'.json')).write_text(json.dumps(v,indent=1))
print([r['id'] for r in out])
