from backbone import *
class Method(Edit):
 def __init__(self):
  super().__init__();self.transport=nn.Parameter(torch.tensor([-4.,-4.,-4.]));self.write=nn.Parameter(torch.zeros(3))
 def post(self,i,c):
  if i==1:c.aux=c.h
  if 2<=i<=4:
   j=i-2;p=self.transport[j].sigmoid()
   delta=c.h-c.x;transfer=p*(c.aux-c.x)
   c.h=c.h+transfer
   c.aux=c.aux-transfer+self.write[j].sigmoid()*delta

