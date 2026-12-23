"""Close decisions before joining against the action ledger. No reconstructed inputs."""
from base import *
p=read(A/'pre.json')[:64];h=read(A/'route.json')[:64]
z=np.load(R/'predictions.npz')
def compute():
 out=[]
 for k in sorted(z.files):
  assert z[k].shape==(64,9)
  for u,v,scores in zip(p,h,z[k]):
   valid=[x for x,j in enumerate(v['swaps'])if j['allowed']]
   # Tie break by resulting sorted tuple, not ID or property labels.
   rank=sorted(valid,key=lambda x:(-scores[x],v['swaps'][x]['subset']))
   top=rank[0] if rank else -1
   pick=top if top>=0 and (k=='nextDiversity'or scores[top]>1e-12)else -1
   out.append(dict(method=k,target=u['target'],forced=top,decision=pick,
      delivered=v['swaps'][pick]['subset']if pick>=0 else v['a5']))
 put(R/'choices.csv',out)
if __name__=='__main__':compute()
