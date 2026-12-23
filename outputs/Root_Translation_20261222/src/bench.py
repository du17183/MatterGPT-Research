import sys,random,os
sys.path.insert(0,'ref')
from common import *
import pandas as pd
G=Path(os.environ['G'])
names={'Join':(ex,4),'Reverse':(load('diag'),0),'Lazy':(ex,5),'Lift':(load('lift'),0),'Lane':(load('lift'),1)}
cnt=load('measure_lift')
def olddata():
 for row in csv.DictReader(open(G/'config/panels.csv')):
  if row['family']!='GFN':continue
  yield row['id'],np.fromfile(G/'data/g'/(row['id']+'.bin'),np.int32).reshape(-1,66)
def bench(data,tag,methods,options,rounds=7,seed=181204,dur=500000,reference_fn=None):
 rng=random.Random(seed);graphs=list(data);rng.shuffle(graphs)
 with open('raw/'+tag+'.csv','w') as f,open('raw/'+tag+'_check.csv','w') as log:
  for ix,(uid,x) in enumerate(graphs):
   g=reference(x,options) if reference_fn is None else reference_fn(x,options)
   opts=options.copy();rng.shuffle(opts)
   for q in opts:
    base=dict(id=uid,n=len(x),K=q[0],U=q[1]);expected=g[q];y=np.empty_like(expected)
    t=execute(x,q,0,y,1,cnt);assert np.array_equal(y,expected),[uid,q,np.where(y!=expected)[0][:4]]
    w=base|dict(zip('eligible shared_events events keys classes nodes slots'.split(),t[2:9]))
    w['sha']=hashlib.sha256(expected.tobytes()).hexdigest()
    write(log,w)
    order=list(methods);reps={};rng.shuffle(order)
    for name in order:
     fn,a=methods[name]
     y.fill(-1);el=execute(x,q,a,y,1,fn)[0];assert np.array_equal(y,expected),(uid,q,name)
     reps[name]=min(100,max(1,round(dur/el)))
    for rep in range(rounds):
     rng.shuffle(order)
     for rank,name in enumerate(order):
      fn,a=methods[name];y.fill(-1)
      d=execute(x,q,a,y,reps[name],fn)
      assert np.array_equal(y,expected),(uid,q,name)
      write(f,base|dict(arm=name,rep=rep,rank=rank,batch=reps[name],ns=d[0],prep=d[1]))
   print(ix,uid,len(x),flush=True)
   f.flush();log.flush()
if __name__=='__main__':bench(olddata(),'dev',names,[(500,20)])

