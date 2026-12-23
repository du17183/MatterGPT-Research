"""Measure attainable time at each stage with the historical matcher, no new pruning here."""
from base import *
from pymatgen.analysis.structure_matcher import StructureMatcher
class Meter(StructureMatcher):
 def _cmp_fstruct(self,*a,**kw):
  yes=super()._cmp_fstruct(*a,**kw);self.tests+=1;self.npass+=int(yes)
  if yes and self.first==0:self.first=clock()
  return yes
 def _get_lattices(self,*a,**kw):
  for i in super()._get_lattices(*a,**kw):self.lattices+=1;yield i
 def _cart_dists(self,*a,**kw):
  t=clock();v=super()._cart_dists(*a,**kw);self.assign+=clock()-t;return v
def profile(stage):
 check(C/'base.sha256');print('core',pin(),flush=True);tasks,pts=data(stage);ids,pairs=unique(tasks)
 assert sha(Path(inspect.getfile(StructureMatcher)).read_bytes())==load(D/'runtime.json')['matcher_sha']
 m=Meter(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=True,attempt_supercell=False)
 m._get_reduced_istructure.cache_clear()
 t=clock();st=prepare(m,pts);prep=clock()-t
 details=[];out={};start=clock()
 for i,j in pairs:
  for x,y in [(i,j),(j,i)]:
   m.tests=m.npass=m.first=m.lattices=m.assign=0
   a=clock();ok=baseline(m,st[x],st[y]);b=clock()
   stage0='HIT' if ok else 'late' if m.npass else 'fraction' if m.tests else 'lattice' if len(st[x])==len(st[y]) else 'size'
   details.append(dict(target=pairs[i,j],a=x,b=y,n=len(st[x]),other=len(st[y]),lattice=m.lattices,shifts=m.tests,pass_anchor=m.npass,cart_ns=m.assign,elapsed_ns=b-a,from_first_pass_ns=(b-m.first if m.first else 0),state=stage0,ok=int(ok)))
   out[x,y]=int(ok)
 elapsed=clock()-start;tot=elapsed+prep
 emit(R/f'{stage}_upper.csv',details)
 summary={k:dict(n=len(z),ns=sum(v['elapsed_ns']for v in z),post_fraction_ns=sum(v['from_first_pass_ns']for v in z),assign_ns=sum(v['cart_ns']for v in z),passes=sum(v['pass_anchor']for v in z))for k in ['HIT','late','fraction','lattice','size']for z in [[v for v in details if v['state']==k]]}
 ns=summary['late']['ns'];pos=summary['HIT']['ns']
 decision=dict(prep_ns=prep,reference_ns=tot,categories=summary,
     optimistic_zero_late_pct=100*ns/tot,post_fraction_only_pct=100*summary['late']['post_fraction_ns']/tot,
     all_negative_search_pct=100*(elapsed-pos)/tot,all_late_and_fraction_pct=100*(ns+summary['fraction']['ns'])/tot,open=bool(ns>=.10*tot))
 print(stage,decision,flush=True)
 save(R/f'{stage}_upper.json',decision)
 truth=[]
 for r in tasks:
  i,j=r['a'],r['b'];l,h=(out[i,j],out[j,i]) if i!=j else (1,1)
  state='same'if l and h else 'one_direction' if l!=h else 'different'
  if 'truth'in r:assert state==r['truth']
  truth.append(dict(**r,ab=l,ba=h,state=state))
 emit(R/f'{stage}_expected.csv',truth)
 print(collections.Counter(z['state']for z in truth))
if __name__=='__main__':profile(sys.argv[1])
