"""Separate diagnostic. Keep the historical Record and the same coprime policy.
Thin drops _process_species, immutable conversion, cache lookup/copy and return-copy.
ForcedD materializes rejected noncoprime structures, keeping historical D kernel."""
from bench import *
import audit
class Thin(Record):
 def native(self,m):
  self.ready=self.s.get_reduced_structure(reduction_algo='niggli').get_primitive_structure()
  self.z=info(self.ready.lattice);self.n=len(self.ready)
def variant(s,arm,m,c):
 if arm=='thinC':return Thin(s,'C',m,c)
 if arm=='forcedD':
  n=c['hnf_certificate'];r=Record(s,'D',m,c)
  if c['hnf_certificate']!=n:r.ensure(c)
  return r
 return build(s,arm,m,c)
def panel(stage):
 core=pin();rng=random.Random(151223)
 ta,st=files(stage);tasks=load(ta);raw=load(st);ids,pairs=unique(tasks)
 gold=read(R/(stage+'_truth.csv'))
 truth=[(int(t['ab']),int(t['ba']))for z in grouped(gold).values()for t in z]
 out=[];by=[]
 for rep in range(1,6 if stage=='b15' else 4):
  if rep%2:order='oldC thinC forcedD oldD SCL TCL DCL'.split();rng.shuffle(order)
  else:order.reverse()
  for seq,arm in enumerate(order):
   pts={i:Structure.from_dict(raw[i])for i in ids}
   gc.collect();gc.disable()
   try:ns,det,vals,c=run(arm,tasks,pts)
   finally:gc.enable()
   del pts
   assert vals==truth
   base=dict(stage=stage,rep=rep,seq=seq,arm=arm,cpu=core)
   out.append(dict(**base,total_ns=ns,prep_ns=sum(p for t,p,s in det),search_ns=sum(s for t,p,s in det),
     flags=2*len(vals),errors=0,digest=sha(bytes(itertools.chain.from_iterable(vals))),**{k:c[k]for k in keys}))
   by.extend(dict(**base,target=tag,prep_ns=p,search_ns=s,total_ns=p+s)for tag,p,s in det)
   print(stage,rep,arm,round(ns/1e6,3),flush=True)
  emit(R/(stage+'_bridge.csv'),out);emit(R/(stage+'_bridge_detail.csv'),by)
if __name__=='__main__':
 for n in ['start','collected','protocol','bridge']:check(C/(n+'.sha256'))
 verify();audit.build=variant
 for stage in sys.argv[1:]:panel(stage)
