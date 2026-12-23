"""Count observed matches of actual conditioning information. No tuning and no creation of targets."""
from collections import Counter
import json,struct,hashlib
from pathlib import Path
B=Path(__file__).resolve().parents[1];E=B.parent
def read(p):return json.loads(p.read_bytes())
f=E/'innovation2-graph-edit-wave41/data/train.json'
s=read(f)
bank=E/'innovation2-q09/raw/recovery.json'
headers=read(E/'innovation2-wave8/config/c2-snapshot.json')
tok={v:t for t,v in headers['stoi'].items()}
def f32(x):return struct.pack("f",x)
def decode(v):return ' '.join(tok[i] for i in v['reencoded']['ids'][1:-1])
def parts(z):
 a=z.split();i=next(i for i,t in enumerate(a) if t in headers['elements']);j=next(j for j in range(i,len(a)) if a[j] in headers['indices'])
 assert not any(t in headers['indices'] for t in a[:i])
 return tuple(sorted(Counter(a[i:j]).items())),tuple(a[:j+1])
def analyze(z):
 t=[parts(r['slices'])+(r['phase'],r['energy']) for r in z]
 out={}
 for k,h in {'composition':lambda c,p,s,e:c,'composition_phase':lambda c,p,s,e:(c,s),'round_2':lambda c,p,s,e:(c,s,round(e,2)),'float32':lambda c,p,s,e:(c,s,f32(e)),'prompt_float32':lambda c,p,s,e:(p,s,f32(e))}.items():
  cnt=Counter(h(*r) for r in t)
  out[k]=[len(t),len(cnt),sum(i>=2 for i in cnt.values()),sum(i>=3 for i in cnt.values())]
 return out
out=dict()
for q in [f,bank]:out[q.name]=hashlib.sha256(q.read_bytes()).hexdigest()
out['W41']=analyze(s)
z=[dict(slices=decode(r),phase=r['reencoded']['system'],energy=r['energy']) for r in read(bank)['rows']]
out['Q09_diagnostic_only']=analyze(z)
print(out)
(B/'raw/support.json').write_text(json.dumps(out,indent=2)+'\n')
