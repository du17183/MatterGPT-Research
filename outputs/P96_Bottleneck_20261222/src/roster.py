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
