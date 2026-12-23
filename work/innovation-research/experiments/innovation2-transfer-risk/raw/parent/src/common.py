from pathlib import Path
from collections import Counter,defaultdict
from itertools import combinations,permutations,groupby
from functools import lru_cache
import ast,hashlib,json,csv,math,time,os,sys,warnings
import numpy as np
B=Path(__file__).resolve().parents[1];E=B.parent
D=B/'raw';R=B/'results';C=B/'config'
def sha(v):return hashlib.sha256(v).hexdigest()
def get(x):return json.loads(x.read_bytes())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
def read(p):
 with p.open(newline='') as f:return list(csv.DictReader(f))
def emit(p,z):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,list(z[0]));w.writeheader();w.writerows(z)
def source():
 path=E/'innovation2-q09/data/mp20-public-train.csv'
 assert sha(path.read_bytes())=='133bab58dba02d316f9f91174839f17802dce648be4e8659d1a42b32b97fa01d'
 return read(path)
def read_cif(z,table):
 from pymatgen.core import Structure
 x=table[z['index']]
 assert sha(x['cif'].encode())==z['sha'] and x['material_id']==z['material']
 with warnings.catch_warnings():
  warnings.simplefilter('ignore')
  st=Structure.from_str(x['cif'],fmt='cif')
 assert reduced([s.specie.symbol for s in st])==z['formula']
 return st
def reduced(seq):
 c=Counter(seq); g=math.gcd(*c.values());return {s:c[s]//g for s in sorted(c)}
def key(f):return tuple(sorted(f.values()))
def check():
 assert sha((C/'plan.json').read_bytes())==(C/'plan.sha256').read_text().split()[0]
 return get(C/'plan.json')
