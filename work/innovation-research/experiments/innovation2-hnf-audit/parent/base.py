import os,sys,math,json,csv,hashlib,time,inspect,collections,itertools,statistics,warnings
from pathlib import Path
from time import perf_counter_ns as clock
import numpy as np
B=Path(__file__).resolve().parents[1];R=B/'results';D=B/'raw';C=B/'config'
E=Path(os.environ.get('EXPDIR',B.parent));P=E.parent/'archive/project/experiments'
q=E/'innovation2-batch15';d=E/'innovation2-batch14';a=E/'innovation2-q01-oracle'
def read(p):
 with p.open(newline='') as f:return list(csv.DictReader(f))
def emit(p,z):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,list(z[0]));w.writeheader();w.writerows(z)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,x):p.write_text(json.dumps(x,separators=(',',':'),allow_nan=False,ensure_ascii=False)+'\n')
def check(p):
 for line in p.read_text().splitlines():
  h,n=line.split(maxsplit=1);assert sha((B/n).read_bytes())==h,n
def pin():
 core=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{core})
 assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
 return core
def freeze():
 from pymatgen.analysis.structure_matcher import StructureMatcher
 return StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=True,attempt_supercell=False)
def files(stage):
 return D/(stage+'_tasks.json'),D/(stage+'_structures.json')
def data(stage):
 from pymatgen.core import Structure
 ta,st=files(stage);return load(ta),{k:Structure.from_dict(v) for k,v in load(st).items()}
def grouped(tasks):
 by=collections.defaultdict(list)
 for t in tasks:by[t['target']].append(t)
 return by
def unique(tasks):
 ids={};pairs={};keys=set()
 for t in tasks:
  i=t['a'];j=t['b'];ids[i]=ids[j]=None
  if i==j or (i,j) in keys:continue
  keys.add((i,j));keys.add((j,i));pairs[i,j]=t['target']
 return list(ids),pairs
def prepare(m,objects):
 # same copied, Niggli-reduced, primitive structures as the reference once per hash
 return {k:m._get_reduced_structure(m._process_species([v])[0],True,True) for k,v in objects.items()}
def baseline(m,x,y):
 if len(x)!=len(y):return False
 assert x.composition.fractional_composition==y.composition.fractional_composition
 a,b,fu,sc=m._preprocess(x,y,skip_structure_reduction=True)
 return bool(m._match(a,b,fu,sc,break_on_match=True) is not None)
