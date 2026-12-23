from common import *
t=table([[2]*8+[4],[3]*8,[1]*8,[5,4],[1,5],[],[],[],[],[]])
cases=[(500,20),(512,20),(513,20),(2048,20)]
with open('results/witness.csv','w') as f:
 for q,g in reference(t,cases).items():
  y=np.empty_like(g)
  for j in range(len(arms)):
   execute(t,q,j,y);compare(t,q,j,y,g,'parallel_limit')
   assert y[0,-1]==1+int(q[0]>=513)
   write(f,dict(arm=arms[j],K=q[0],U=q[1],classes=y[0,-1],first=y[0,:3].tolist(),second=y[0,10:13].tolist()))

