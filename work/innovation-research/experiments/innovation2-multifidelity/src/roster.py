"""Roster only; do not materialize held-out response values. Prior IDs include previous side experiments."""
import hashlib,zipfile,json,math,csv,collections,sys,os
from pathlib import Path
B=Path(__file__).resolve().parents[1];E=Path(os.getenv('EXPDIR',B.parent));A=B/'raw';C=B/'config';R=B/'results'
def sha(v):return hashlib.sha256(v).hexdigest()
def H(v):return sha(v.encode())
def load(p):return json.loads(p.read_bytes())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=1,allow_nan=False)+'\n')
def read(p):
 with p.open()as f:return list(csv.DictReader(f))
def emit(p,v):
 with p.open('w',newline='') as f:
  a=csv.DictWriter(f,fieldnames=v[0].keys());a.writeheader();a.writerows(v)
def key(x):
 d=collections.Counter(x);g=math.gcd(*d.values());return tuple((k,v//g)for k,v in sorted(d.items()))
def source():
 f=E/'innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip'
 assert sha(f.read_bytes())=='03e5af365067117d97c73b83fc74b86f79cdba4cc592b346f5aa2209a24c3925'
 with zipfile.ZipFile(f)as z:return json.load(z.open('jdft_3d-8-18-2021.json'))
def paired(x):
 return all(isinstance(x[k],(int,float))and math.isfinite(x[k])for k in ['optb88vdw_bandgap','mbj_bandgap'])
