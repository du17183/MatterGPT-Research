import json,sys,time,hashlib,resource
from pathlib import Path
from neighbor_guard import *
from ase import Atoms
from ase.data import covalent_radii
from ase.neighborlist import neighbor_list
from ase.geometry import minkowski_reduce
from pymatgen.io.ase import AseAtomsAdaptor
from pymatgen.core import Structure
import numpy as np
B=Path(__file__).resolve().parents[1];E=B.parent;A=B/'raw';stats=[]
def digest(i,j,d,S):
 perm=np.lexsort((S[:,2],S[:,1],S[:,0],j,i))
 return np.stack([i,j,*S.T]).T[perm],d[perm]
def check(a,c,tag,red=False):
 radii=covalent_radii[a.numbers]
 st=time.perf_counter()
 ii,jj,dd,S=enumerate_exact(a,c)
 t=time.perf_counter()-st
 if red:
  # Independent native ASE bin enumeration in an equivalent reduced cell.
  b=a.copy();cell,u=minkowski_reduce(a.cell);b.set_cell(cell,scale_atoms=False)
  i,j,sh=neighbor_list('ijS',b,c+1e-8,self_interaction=False)
  shifts=sh@u
  dv=a.positions[j]-a.positions[i]+shifts.dot(a.cell.array)
  d=np.sqrt((dv*dv).sum(axis=1))
  keep=d<c;i,j,d,shifts=i[keep],j[keep],d[keep],shifts[keep]
 else:
  i,j,d,shifts=neighbor_list('ijdS',a,c,self_interaction=False)
 rows,ds=digest(i,j,d,shifts);rows2,ds2=digest(ii,jj,dd,S)
 assert np.array_equal(rows,rows2) and np.array_equal(ds,ds2),tag
 close=bool((dd<.52*(radii[ii]+radii[jj])).any())
 assert close==bool((d<.52*(radii[i]+radii[j])).any())
 stats.append(dict(tag=tag,basis_control=red,n=len(a),c=c,upper=screen(a.cell.array,len(a),c),pairs=len(dd),dmin=float(dd.min()) if len(dd) else None,collision=close,cond=float(np.linalg.cond(a.cell.array)),volume_per_atom=float(a.get_volume()/len(a)),seconds=t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,signature=hashlib.sha256(rows.tobytes()+ds.tobytes()).hexdigest()))
 print(tag,len(dd),close,stats[-1]['dmin'],t) if tag.startswith('slot') else None
for i in (0,1,2):
 d=np.load(A/f'terminal_{i}.npz');a=Atoms(numbers=d['numbers'],cell=d['cell'],positions=d['positions'],pbc=True)
 check(a,float(d['cut']),'slot'+str(i),i==1)
rng=np.random.default_rng(2785)
for i in range(24):
 a=Atoms('Si'+str(i%8+2),cell=np.diag(rng.uniform(2,8,3))+.6*rng.normal(size=(3,3)),scaled_positions=rng.uniform(-2.,2.,size=(i%8+2,3)),pbc=True)
 check(a,3.4,'stress'+str(i))
for i in [1.,np.nextafter(1.,2.),np.nextafter(1.,0.)]:
 check(Atoms('Si2',cell=np.eye(3)*4,positions=[[0,0,0],[1,0,0]],pbc=True),i,'boundary'+str(i))
for f in sorted((E/'innovation2-batch04/raw').glob('live-dev-*-six/pool_*/draw-*/p96/structures/*.json')):
 a=AseAtomsAdaptor.get_atoms(Structure.from_dict(json.loads(f.read_bytes())))
 c=max(float(np.min(a.cell.lengths())+1.e-4),2.4*max(covalent_radii[a.numbers]))
 check(a,c,str(f.relative_to(E)))
(A/'guard-tests.json').write_text(json.dumps(stats,indent=1))
print('tested',len(stats))
