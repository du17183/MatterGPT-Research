from pathlib import Path
from collections import Counter,defaultdict
import json,csv,ast,sys,hashlib,os,math
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from sympy import Matrix,ZZ
from sympy.matrices.normalforms import smith_normal_form
B=Path(__file__).resolve().parents[1]; E=B.parent; P=E.parent/'archive/project/experiments'; T=E/'innovation2-batch12'; Q=E/'innovation2-q09'; REF=B.parents[3]/'slices-inverse-generation'
D=B/'data';R=B/'raw'
def read(p):return json.loads(p.read_bytes())
def rows(p):
 with p.open() as f:yield from csv.DictReader(f)
def lines(p):
 with p.open() as f:
  for l in f:yield json.loads(l)
def dump(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=1)+'\n')
def save(p,rs):
 rs=list(rs)
 with p.open('w') as f:
  wr=csv.DictWriter(f,list(rs[0]),lineterminator='\n');wr.writeheader();wr.writerows(rs)
def sha(s):return hashlib.sha256(s.encode() if isinstance(s,str) else s).hexdigest()
def loadsrc(pattern,names):
 src=next(P.glob(pattern))
 nodes=[x for x in ast.parse(src.read_text()).body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names.split()]
 assert len(nodes)==len(names.split()),pattern
 exec(compile(ast.Module(nodes,[]),str(src),'exec'),globals())
loadsrc('P96_*/src/matrix_solver.py','forest_system')
loadsrc('P74_*/src/matrix74.py','subgroups')
loadsrc('P167_*/src/formal173.py','ext_gcd col_hnf certificate good_basis verify')
snapshot=read(E/'innovation2-wave8/config/c2-snapshot.json')
itos={v:k for k,v in snapshot['stoi'].items()};elements=set(snapshot['elements'])
def unpack(s):
 w=s.split();k=next(i for i,v in enumerate(w) if v.isdecimal())
 atoms=[a for a in w[:k] if a in elements]
 assert (len(w)-k)%3==0
 ed=[(int(w[i]),int(w[i+1]),*('-o+'.index(c)-1 for c in w[i+2])) for i in range(k,len(w),3)]
 return atoms,ed
def exact(n,ed):
 a=np.asarray(ed,dtype=np.int64)
 _,c,_,_,_,cc,*_=forest_system(n,a)
 groups,lift=subgroups(cc,c,a)
 w=c@a[:,2:]
 diag=groups[0]['smith_invariants'] if len(cc)==1 else smith(w)
 return groups,lift,diag
def smith(w):
 if not len(w):return []
 z=smith_normal_form(Matrix(np.asarray(w).T.tolist()),domain=ZZ)
 return [abs(int(z[i,i])) for i in range(min(z.shape)) if z[i,i]]
def kind(cc,di):
 return 'disconnected' if cc>1 else 'rank_low' if len(di)<3 else 'index_high' if math.prod(di)>1 else 'unit'
def textof(ids):return ' '.join(itos[i] for i in ids[1:-1])
