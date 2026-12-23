"""Quantify every ties-in-optimal-assignment outcome at fixed triples. No retuning."""
from assign import *
out=[]
for split in ('dev','confirm'):
 data=dict(np.load(R/(split+'_matrix.npz')));Y=labels(split).reshape(-1,6,6)
 all_hits=cls(Y[:,:,None,:],centers[:,None])==1
 for k,s in data.items():
  ix,w=top3(scorematrix(s))
  actual=np.take_along_axis(all_hits,ix,axis=-1).sum(-1)
  a=np.arange(6)
  chosen=w[:,a,perms].sum(-1)
  val=actual[:,a,perms].sum(-1)
  tied=chosen.max(1,keepdims=True)-chosen<=1e-10
  low=np.where(tied,val,99).min(1);high=np.where(tied,val,-99).max(1)
  out.append(dict(panel=split,method=k,n=len(val),ties=int((tied.sum(1)>1).sum()),sensitive=int((low<high).sum()),min=int(low.sum()),max=int(high.sum())))
emit(R/'ties.csv',out)
