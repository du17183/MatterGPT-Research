from check import *
import csv
f=bind("account","execute","ipiiipip")
with open('results/lemma.csv','w') as out:
 print('D,B,n,scalar,shared,ratio,events',file=out)
 for w in [2,3]:
  for b in [8,18,27,36,64]:
   p=5*w;n=p*b
   x=np.zeros((n,66),np.int32);z=np.array([divmod(i,p) for i in range(n)],np.int32)
   for i,(j,a) in enumerate(z):
    if a<4*w:
     x[i,65]=w;x[i,:w]=np.arange(w)+1+j*p+(a//w+1)*w
   y=oracle(x);assert not np.any(y)
   u=np.full_like(y,-1);d=np.zeros(12,dtype=np.int64)
   f(4,ptr(x),n,500,20,ptr(u),1,ptr(d));assert np.array_equal(y,u)
   c0=check((w,b),x,z,p,b,y)
   exact=w*sum((5-level)*w**level for level in range(1,5))
   assert c0[6:8]==[p,b] and c0[8]==exact and d[2]==b*exact and not d[5],(w,b,c0,d)
   print(w,b,n,d[2],c0[8],d[2]/c0[8],d[5],sep=',',file=out)

