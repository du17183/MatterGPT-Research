"""Supplemental intervention, independent repeats. Do not replace the primary panel."""
import audit
from bench import *
def bypass(*args):return True # force every g=2..12 to fall back to primitive reduction
def test(stage):
 pin();verify();rng=random.Random(151223)
 ta,st=files(stage);tasks=load(ta);raw=load(st);ids,pairs=unique(tasks)
 gold=read(R/(stage+'_truth.csv'))
 truth=[(int(t['ab']),int(t['ba']))for batch in grouped(gold).values()for t in batch]
 rs=[];by=[]
 for rep in range(1,6 if stage=='b15' else 4):
  if rep%2:order='NPE NPL DPE DPL DCE DCL SPE SCL'.split();rng.shuffle(order)
  else:order.reverse()
  for seq,arm in enumerate(order):
   audit.evaluate=bypass if arm[0]=='N' else evaluate
   pts={i:Structure.from_dict(raw[i])for i in ids}
   gc.collect();gc.disable()
   try:ns,det,vals,c=run(arm,tasks,pts)
   finally:gc.enable()
   del pts
   assert vals==truth,(stage,arm)
   prefix=dict(stage=stage,arm=arm,rep=rep,seq=seq,cpu=pin())
   rs.append(dict(**prefix,total_ns=ns,prep_ns=sum(p for t,p,s in det),search_ns=sum(s for t,p,s in det),
     flags=len(vals)*2,errors=0,digest=sha(bytes(itertools.chain.from_iterable(vals))),**{k:c[k]for k in keys}))
   by.extend(dict(**prefix,target=tag,prep_ns=p,search_ns=s,total_ns=p+s)for tag,p,s in det)
   print(stage,rep,arm,round(ns/1e6,3),flush=True)
  emit(R/(stage+'_bypass.csv'),rs);emit(R/(stage+'_bypass_detail.csv'),by)
 audit.evaluate=evaluate
if __name__=='__main__':
 for n in ['start','collected','protocol','supplement']:check(C/(n+'.sha256'))
 for stage in sys.argv[1:]:test(stage)
