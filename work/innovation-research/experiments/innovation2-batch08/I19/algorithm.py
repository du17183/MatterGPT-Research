from backbone import *
class Method(History):
 def __init__(self):
  super().__init__();self.mask=nn.Embedding(4,D)
 def post(self,i,c):
  if i==5:
   e=self.index[c.ids];t=self.image[c.ids];idx=torch.arange(1,21,device=e.device)
   left=F.pad(e[:,:-2],(2,0))[:,:e.size(1)]
   right=F.pad(e[:,:-1],(1,0))
   inc=((left[:,:,None]==idx)|(right[:,:,None]==idx))&t[:,:,3:].bool()
   axis=(inc[:,:,:,None]&(t[:,:,None,:3]!=0)).float()
   seen=self.prefix(axis,c)>0
   q=self.now(e,c)
   covered=(seen&(q[:,:,None,None]==idx[:,None])).any(-2).sum(-1)
   c.h=c.h+.019*self.mask(covered)*(q>0).unsqueeze(-1)

