import os,sys,csv,json,hashlib,math,itertools,collections,warnings,time
from pathlib import Path
import numpy as np
from pymatgen.core import Structure,Lattice
from pymatgen.analysis.structure_matcher import StructureMatcher,ElementComparator
from pymatgen.analysis.structure_prediction.volume_predictor import DLSVolumePredictor
from pymatgen.util.coord import pbc_shortest_vectors
B=Path(__file__).resolve().parents[1];E=B.parent;R=B/'results';A=B/'raw';C=B/'config'
def sha(x):return hashlib.sha256(x).hexdigest()
def save(p,x):p.write_text(json.dumps(x,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n')
def load(p):return json.loads(p.read_bytes())
def read(p):
 with p.open() as f:return list(csv.DictReader(f))
def emit(p,rows):
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def check(fn):
 for line in (C/fn).read_text().splitlines():
  h,n=line.split(maxsplit=1);assert sha((B/n).read_bytes())==h,n
GRID=np.array([1+k/200 for k in range(-24,25)])
def snap(k):
 return min(map(float,GRID),key=lambda x:(abs(x-k),abs(x-1),x))
def key(els):return '-'.join(sorted(set(els)))
def pack(stage):
 q=E/{45:'innovation2-b3-reuse-wave45',46:'innovation2-b3-confirmation-wave46'}[stage]
 reg={r.split(maxsplit=1)[1]:r.split()[0]for r in (q/f'W{stage}_SHA256SUMS').read_text().splitlines()}
 def verify(name):
  x=(q/name).read_bytes();assert sha(x)==reg[name];return json.loads(x)
 rows=verify('config/locked-inputs.json');defs=[];refs=[];src=[]
 for item in rows:
  i=item['id']
  paths=sorted(t for t in reg if t.endswith('_A3_'+i+'/structures/0000.json') and ((t.startswith('raw/paired/') and stage==45) or (stage==46 and '_native_' in t and t.split('/')[1]in ['L','R'])))
  assert len(paths)==3 and len({reg[p] for p in paths})==1,(i,len(paths))
  p=paths[0];s=verify(p);u=item['atoms'];ref=Structure(u['lattice_mat'],u['elements'],u['coords'],coords_are_cartesian=u['cartesian'])
  st=Structure.from_dict(s);assert st.composition==ref.composition
  defs.append(dict(id=i,system=key(u['elements']),band=item['band'],structure=s))
  refs.append(dict(id=i,reference=ref.as_dict()))
  src.append(dict(id=i,seed=item['seed'],system=key(u['elements']),formula=repr(item['formula']),input_sha=reg['config/locked-inputs.json'],native_sha=reg[p],reference_sha=sha(json.dumps(u,sort_keys=True).encode()),native_replicates='|'.join(paths)))
 assert len(rows)==len({r['formula']for r in src})=={45:48,46:84}[stage]
 save(A/f'W{stage}_input.json',defs);save(A/f'W{stage}_truth.json',refs);emit(A/f'W{stage}_manifest.csv',src)
def strict():return StructureMatcher(ltol=.05,stol=.10,angle_tol=2,primitive_cell=True,scale=False,attempt_supercell=False,comparator=ElementComparator())
def standard():return StructureMatcher(ltol=.2,stol=.30,angle_tol=5,primitive_cell=True,scale=True,attempt_supercell=False)
def pair(m,a,b):
 m._get_reduced_istructure.cache_clear()
 return int(m.fit(a,b)),int(m.fit(b,a))
def transform(s,q):
 if q==1.:return s.copy()
 return Structure(s.lattice.matrix*q,s.species,s.frac_coords)
def dls(s):
 try:
  with warnings.catch_warnings():
   warnings.simplefilter('ignore');k=float((DLSVolumePredictor().predict(s.copy())/s.volume)**(1/3))
  if not 0<k<math.inf:raise ArithmeticError()
  return k,'OK'
 except Exception as e:return 1.,type(e).__name__
def valid(s):
 l=s.lattice;h=l.matrix;f=s.frac_coords
 v=s.volume/len(s)
 a=np.asarray([i for i in itertools.product(range(-2,3),repeat=3)if any(i)])
 m=np.linalg.norm(a@l.get_lll_reduced_lattice().matrix,axis=1).min()
 if len(f)>1:
  d=np.linalg.norm(pbc_shortest_vectors(l,f,f),axis=-1);np.fill_diagonal(d,np.inf);m=min(m,d.min())
 return int(m>=.75 and np.linalg.cond(h)<=100 and 2<=v<=150)
def score(s,t,q):
 p=transform(s,q);a,b=pair(strict(),p,t)
 return dict(scale=q,ab=a,ba=b,match=a*b,valid=valid(p),logerr=abs(math.log(p.volume/t.volume)))
def cases(stage):
 return [(r['id'],Structure.from_dict(r['structure']),Structure.from_dict(v['reference']))for r,v in zip(load(A/f'W{stage}_input.json'),load(A/f'W{stage}_truth.json'),strict=True) if r['id']==v['id']]
def cpu():
 assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
