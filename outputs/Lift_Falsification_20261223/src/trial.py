from check import *
assert os.sched_getaffinity(0)=={4}
def write(f,r):
 w=csv.DictWriter(f,r.keys())
 if not f.tell():w.writeheader()
 w.writerow(r)
def run():
 rng=random.Random(77624);items=panel();rng.shuffle(items)
 with open('raw/times.csv','w') as log,open('raw/verify.csv','w') as vf:
  for i,item in enumerate(items):
   uid=item['uid'];p=item['p'];b=item['B']
   tests=list(variants(item));rng.shuffle(tests)
   for label,x,z,gold in tests:
    c=check(uid,x,z,p,b,gold)
    row={k:item[k] for k in ('uid','db','id','p','B','n','band','cut')}
    row.update(layout=label,missing=b*p-len(x),input=sha(x),target=sha(gold),tags=sha(z),classes=int((gold[:,:200:10]>0).sum()))
    row.update(dict(zip('autoP autoB autoVisits autoEvents autoPaid autoKept tagP tagB tagVisits tagEvents tagPaid tagKept old'.split(),c)))
    write(vf,row)
    for u in ['auto','tag']:
     if row[u+'P']:assert row[u+'Kept']==row['classes']
    order=list(range(len(modes)));rng.shuffle(order)
    rep={};y=np.empty_like(gold)
    for j in order:
     ns=call(j,x,z,p,b,y)[0];rep[j]=min(72,max(1,round(335000/ns)))
    for r in range(7):
     rng.shuffle(order)
     for rank,m in enumerate(order):
      y.fill(-1);d=call(m,x,z,p,b,y,rep[m])
      assert np.array_equal(y,gold),(uid,label,modes[m])
      write(log,dict(uid=uid,layout=label,arm=modes[m],r=r,pos=rank,rep=rep[m],elapsed=d[0],prep=d[1]))
   log.flush();vf.flush()
   print(i+1,uid,flush=True)
if __name__=='__main__':run()

