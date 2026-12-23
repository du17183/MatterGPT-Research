from trial import *
cf=bind('challenge','measure','ipipiipip')
def one(m,x,z,p,b,y,rep):
 if m<6:return call(m,x,z,p,b,y,rep,cf)
 return call(7 if m==6 else 8,x,z,p,b,y,rep)
def measure_again():
 items=panel();rng=random.Random(359185);rng.shuffle(items)
 arms=['Auto','VG','VF','TagCost','VGTag','VFTag','KeyJoin','Lift27']
 seen={(a['uid'],a['layout']):a for a in csv.DictReader(open('raw/verify.csv'))}
 with open('raw/challenge.csv','w') as f:
  for i,item in enumerate(items):
   g=list(variants(item));rng.shuffle(g)
   for label,x,z,gold in g:
    b,p,uid=item['B'],item['p'],item['uid'];t=seen[(uid,label)]
    assert t['target']==sha(gold)
    # Given a creation-time site ordinal that travels with a vertex. Decode both coordinates in the timed region.
    z=(z[:,0]*p+z[:,1]).copy()
    order=list(range(8));rng.shuffle(order)
    y=np.empty_like(gold);reps={}
    for m in order:
     y.fill(-1);d=one(m,x,z,p,b,y,1)
     assert np.array_equal(gold,y),(uid,label,m)
     if m<6:
      key='auto' if m<3 else 'tag'
      assert list(d[2:4])==[int(t[key+'P']),int(t[key+'B'])]
     reps[m]=min(72,max(1,round(335000/d[0])))
    for r in range(7):
     rng.shuffle(order)
     for rank,m in enumerate(order):
      y.fill(-1);d=one(m,x,z,p,b,y,reps[m])
      assert np.array_equal(y,gold),(uid,label,m,r)
      write(f,dict(uid=uid,layout=label,arm=arms[m],r=r,pos=rank,rep=reps[m],elapsed=d[0],prep=d[1]))
   f.flush()
   if i%20==0:print(i,uid,flush=True)
measure_again()

