from pathlib import Path
from itertools import combinations,permutations,product
from collections import Counter,defaultdict
from hashlib import sha256
import json,math,csv,sys
import numpy as np
W=Path(__file__).resolve().parents[1];E=W.parent
G=E/'innovation2-polymorph-gap';Q=E/'innovation2-q01-oracle';S=E/'innovation2-q07'
A=W/'raw';R=W/'results';C=W/'config'
def sha(p):return sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=1,default=lambda x:x.item())+'\n')
def rows(p):return list(csv.DictReader(p.open()))
def put(p,rr):
 rr=list(rr);assert rr
 with p.open('w',newline='')as f:
  b=csv.DictWriter(f,fieldnames=list(rr[0]));b.writeheader();b.writerows(rr)
def chem(sym):
 hist=Counter(sym);g=math.gcd(*hist.values())
 return ''.join(f'{k}{hist[k]//g}'for k in sorted(hist)),'-'.join(sorted(hist))
metric=['reasonable','unique','d4_unique','eform_hit','gap_hit','joint_unique']
def classify(delta):
 if min(delta[:5])<0 or delta[5]<0:return 'loss'
 return 'win' if delta[5]>0 else 'flat'
def sub(ix):return ''.join(map(str,sorted(ix)))
def fixhash(v):return sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
