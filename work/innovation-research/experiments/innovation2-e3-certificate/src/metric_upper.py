from base import *
from pymatgen.core import Lattice
class ClockLattice(Lattice):
 def find_mapping(self,*args,**kw):
  t=clock();value=super().find_mapping(*args,**kw)
  self.find_ns=clock()-t
  return value
def run(stage):
 pin();check(C/'metric.sha256')
 tasks,pts=data(stage);ids,pairs=unique(tasks)
 rows=read(R/(stage+'_upper.csv'));active={r[k] for r in rows if int(r['lattice']) for k in ['a','b']}
 native={z[k]:int(z[f]) for z in rows for k,f in [('a','n'),('b','other')]}
 retained=sum(int(r['elapsed_ns']) for r in rows if int(r['lattice']))
 head=load(R/(stage+'_upper.json'));tot=head['reference_ns']
 out=[]
 for i,s in pts.items():
  if i not in native:continue
  l=ClockLattice(s.lattice.matrix)
  start=clock();m=l.get_niggli_reduced_lattice();t=clock()-start
  g=math.gcd(*collections.Counter(x.species_string for x in s).values())
  out.append(dict(sha=i,target=next(v for (a,b),v in pairs.items() if i in (a,b)),gcd=g,n=len(s),new_n=native[i],needed=int(i in active),cost_ns=t,find_ns=l.find_ns))
 emit(R/(stage+'_metric.csv'),out)
 ideal=retained+sum(x['cost_ns']for x in out)
 fns=sum(x['find_ns']for x in out if not x['needed'] and x['n']==x['new_n'])
 ans=dict(sha_count=len(out),passing_incident=len(active),eligible_count=sum(not x['needed'] and x['n']==x['new_n']for x in out),
   potential_basis_ns=fns,basis_ns=sum(x['find_ns']for x in out),reference_ns=tot,model_cost_ns=ideal,retained_match_ns=retained,
   proxy_pct=100*fns/ideal,reference_pct=100*fns/tot,open=bool(fns>=.1*ideal))
 save(R/(stage+'_metric_bound.json'),ans);print(stage,ans)
if __name__=='__main__':
 assert not load(R/'b14_upper.json')['open']
 for a in ('b14','q01'):run(a)
