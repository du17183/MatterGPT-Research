from backbone import *
class Method(Adapter):
 def objective(self,l,c,y,m):
  z=m.head(m.ln_f(m.linear(torch.cat(c.hist[4].unbind(0),-1))))[:,1:]
  ref=m.head(m.ln_f(m.linear(torch.cat(c.h.detach().unbind(0),-1))))[:,1:].detach()
  kl=F.kl_div((z/2).log_softmax(-1),(ref/2).softmax(-1),reduction='none').sum(-1)
  return l+.04*kl[y>=0].mean()

