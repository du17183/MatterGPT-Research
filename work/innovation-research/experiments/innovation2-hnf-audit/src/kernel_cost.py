"""Diagnostic kernel microbenchmark. Hot arrays, no Python call on each repeat.
D and T use the same m-anchor subset. S includes the full intersection pass.
Results are diagnostic only. Never used for the promotion gate or to adjust full runtimes."""
from audit import *
import random,gc
def main():
 pin();verify();rng=random.Random(151223);rows=[]
 for stage in ('b14','q01','b15','ext'):
  tasks,pts=data(stage)
  for i,(h,s) in enumerate(pts.items()):
   grp,g=groups(s)
   if g not in tables:continue
   lat=s.lattice.get_niggli_reduced_lattice()
   box=info(lat)[13:16];repeat=1024 if g<=4 else 128
   methods=list('STD');rng.shuffle(methods)
   for arm in methods:
    fc,ln=ensure_array(s,lat,grp,arm)
    ls=np.array(ln,np.int32);params=args(arm,fc,ls,g,box)
    expected=kernel.repeat_solve(1,*params)
    ts=[]
    for rep in range(3):
     t=clock();result=kernel.repeat_solve(repeat,*params);ns=clock()-t
     assert result==repeat*expected;ts.append(ns)
    rows.append(dict(stage=stage,sha=h,g=g,m=ln[0],n=len(s),arm=arm,possible=expected,reps=repeat,round1_ns=ts[0],round2_ns=ts[1],round3_ns=ts[2],per_check_ns=statistics.median(ts)/repeat))
  for arm in 'STD':
   v=[r for r in rows if r['stage']==stage and r['arm']==arm]
   print(stage,arm,len(v),sum(t['per_check_ns']for t in v)/1e6,'ms equivalent',flush=True)
 emit(R/'micro.csv',rows)
if __name__=='__main__':main()
