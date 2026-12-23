"""Verify the archived measurement domain, outside timing. Fail closed for other inputs."""
from paths import *
from pymatgen.analysis.structure_matcher import StructureMatcher
for k in [Lattice,Structure,StructureMatcher]:
 assert sha(Path(inspect.getfile(k)).read_bytes())==load(D/'versions.json')[k.__name__]
for stage in ['b14','q01']:
 tasks,pts=data(stage);m=freeze();c=collections.Counter()
 for x in pts.values():
  assert all(x.lattice.pbc) and x.is_ordered
  t=Record(x,'F',m,c)
  if t.pending:
   # Reconstruct exact integer mapping of the basis. A nonunit determinant would invalidate the certificate.
   r=t.ensure(c)
   transform=r.lattice.matrix @ x.lattice.inv_matrix
   assert np.max(abs(transform-np.rint(transform)))<1e-7 and abs(round(np.linalg.det(transform)))==1
 assert c['delayed']==c['coprime']+c['order_certificate']
 for task in tasks:
  a,b=[pts[task[k]]for k in ('a','b')]
  assert a.composition.fractional_composition==b.composition.fractional_composition
 print(stage,len(pts),'structures,',c['delayed'],'unit determinants checked; domain PASS')
