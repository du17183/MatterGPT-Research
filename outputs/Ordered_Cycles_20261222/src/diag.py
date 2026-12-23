from common import *
import random
diag=load('diag');rng=random.Random(713252)
methods=[('Reverse',0,diag),('NXBound',1,diag),('Join',4,ex),('Lazy',5,ex)]
lst=[row for row in panels() if row['family'] in ['GFN','NCI1','DD','COIL-DEL']]
rng.shuffle(lst)
q=(500,20)
with open('raw/supplement.csv','w') as f,open('raw/binding.csv','w') as b:
 for row in lst:
  t=matrix(row);gold=reference(t,[q])[q];y=np.empty_like(gold)
  caps=[8,64,500,2**30]
  new={}
  for cap in caps:
   y.fill(-1);execute(t,(cap,20),4,y)
   new['diff'+str(cap)]=np.any(y!=gold,axis=1).sum()
  assert not new['diff500']
  reps={};bad={}
  for name,j,fn in methods:
   y.fill(-1);elapsed=execute(t,q,j,y,1,fn)
   bad[name]=np.any(y!=gold,axis=1).sum()
   reps[name]=max(1,min(240,round(420000/elapsed[0])))
  write(b,dict(id=row['id'],**bad,**new))
  for rep in range(7):
   rng.shuffle(methods)
   for rank,(name,j,fn) in enumerate(methods):
    if bad[name]:continue
    y.fill(-1);d=execute(t,q,j,y,reps[name],fn)
    assert np.array_equal(y,gold)
    write(f,dict(id=row['id'],arm=name,rep=rep,rank=rank,batch=reps[name],ns=d[0],prep=d[1]))
  f.flush();b.flush()
print('verified',len(lst))

