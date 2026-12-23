"""Offline truth only. Never used to select sites or choose experimental methods."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'parent'))
from base import *
from pymatgen.core import Lattice,Structure
from pymatgen.analysis.structure_matcher import StructureMatcher
def reference(stage):
 check(C/'start.sha256');check(C/'collected.sha256')
 for v in (Lattice,Structure,StructureMatcher):
  assert sha(Path(inspect.getfile(v)).read_bytes())==load(B/'parent/versions.json')[v.__name__]
 tasks,pts=data(stage)
 m=freeze();m._get_reduced_istructure.cache_clear()
 if stage in ('q01','b14'):
  exp=read(D/(stage+'_expected.csv'))
 else:exp=None
 out=[];cache={}
 for j,t in enumerate(tasks):
  a,b=t['a'],t['b']
  assert pts[a].composition.fractional_composition==pts[b].composition.fractional_composition
  for i,k in [(a,b),(b,a)]:
   if (i,k)not in cache:cache[i,k]=int(m.fit(pts[i],pts[k]))
  x=cache[a,b];y=cache[b,a]
  result='same' if x and y else 'different' if x==y else 'one_direction'
  if 'decision'in t:assert t['decision']==result
  if exp:assert (x,y)==(int(exp[j]['ab']),int(exp[j]['ba']))
  out.append(dict(**t,ab=x,ba=y,status=result))
 emit(R/(stage+'_truth.csv'),out)
 print(stage,len(out),'slots',len(pts),'objects',collections.Counter(r['status'] for r in out),flush=True)
if __name__=='__main__':
 pin()
 for stage in sys.argv[1:]:reference(stage)
