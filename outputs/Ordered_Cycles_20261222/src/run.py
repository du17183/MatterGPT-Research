from common import *
import random
# Each graph (including all arms) pinned to one physical core.
worker=int(sys.argv[1]);cores=[2,4,6,12];assert os.sched_getaffinity(0)=={cores[worker]}
rng=random.Random(324122+worker)
lst=panels()[worker::len(cores)];rng.shuffle(lst)
with open(f'raw/timing{worker}.csv','w') as timing,open(f'raw/count{worker}.csv','w') as tally:
 for idx,row in enumerate(lst):
  uid=row['id'];x=matrix(row);gold=reference(x)
  if row['family']=='GFN':
   eq=np.fromfile('data/abi/'+uid+'.bin',np.int32)
   n,w,h=eq[:3]
   a=eq[3+n+n*w:].reshape(n,221)
   assert (a[:,0]==np.arange(1,n+1)).all() and np.array_equal(a[:,1:],gold[500,20]),uid
  order=list(cases);rng.shuffle(order)
  for q in order:
   base=dict(id=uid,worker=worker,K=q[0],U=q[1])
   target=gold[q];sig=hashlib.sha256(target.tobytes()).hexdigest()
   y=np.empty_like(target)
   seq=list(range(len(arms)));rng.shuffle(seq);reps={}
   for j in seq:
    y.fill(-1);d=execute(x,q,j,y,1,count)
    compare(x,q,j,y,target,uid)
    write(tally,base|dict(arm=arms[j],sha=sig,legacy=int(row['family']=='GFN' and q==(500,20)))|dict(zip(fields[2:],d[2:])))
    y.fill(-1);r=execute(x,q,j,y)
    compare(x,q,j,y,target,uid)
    reps[j]=max(1,min(240,int(390000/r[0]+0.5)))
   for rep in range(7):
    rng.shuffle(seq)
    for rank,j in enumerate(seq):
     y.fill(-1)
     d=execute(x,q,j,y,reps[j])
     compare(x,q,j,y,target,uid)
     write(timing,base|dict(arm=arms[j],rep=rep,rank=rank,batch=reps[j],ns=d[0],prep=d[1]))
  print(idx,uid,len(x),time.time(),flush=True)
  timing.flush();tally.flush()

