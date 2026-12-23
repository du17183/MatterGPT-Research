from core import *
class Method(Plain):
 """Tree DP: signed update sharing along the vocabulary trie."""
 @torch.no_grad()
 def optimize(self,origin,ds):
  # Action is prune/split a branch. Additive squared error with complexity cost.
  residual=self.w-origin;log=[];weight=self.w.clone()
  def tree(idx,depth):
   mask=classes.to(origin.device)
   parent=residual[idx].mean(0)
   merged=(residual[idx]-parent).square().sum().item()+.002
   key=[itos[k] for k in idx]
   if depth==0:codes=[role(t) for t in key]
   elif depth<4:codes=[t[depth-1:depth] for t in key]
   else:codes=[0]*len(idx)
   groups=[[n for n,k in zip(idx,codes) if k==a] for a in sorted(set(codes))]
   if len(groups)==1 or depth>=3:
    weight[idx]=origin[idx]+parent;return merged
   split=sum(tree(g,depth+1) for g in groups)
   if merged<=split:weight[idx]=origin[idx]+parent
   log.append(dict(state=idx,action='share' if merged<=split else 'split',reward=-min(merged,split),split=split,merge=merged))
   return min(merged,split)
  tree(list(range(N)),0);self.w.copy_(weight);return log
