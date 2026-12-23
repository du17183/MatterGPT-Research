from data import B,E,REF,R,S,V,itos,read,save,sha
import torch, math, time, sys, random, importlib.util
from torch import nn
from torch.nn import functional as F

D=512
N=len(V)
def ce(z,y):
 return F.cross_entropy(z.flatten(0,-2),y.flatten(),ignore_index=-100,reduction='none').view_as(y)
def average(x,y):
 return x.sum()/(y>=0).sum()
def role(t):
 return 0 if t.isdecimal() else 1 if t in read_labels else 2 if t=='<' else 3
read_labels=set(read(S)['labels'])
classes=torch.tensor([role(itos[i]) for i in range(N)])
class Plain(nn.Module):
 def __init__(self,w):
  super().__init__()
  self.w=nn.Parameter(w.clone())
 def forward(self,x):return F.linear(x,self.w)
 def loss(self,x,y,r,z):return average(ce(z,y),y)
 def prepare(self,data):pass
def loadmod(name):
 s=importlib.util.spec_from_file_location(name,B/name/'algorithm.py')
 a=importlib.util.module_from_spec(s);s.loader.exec_module(a);return a
def get(name,w):
 return (Plain if name=='mle' else loadmod(name).Method)(w)
def sync(dev):
 if dev=='cuda':torch.cuda.synchronize()
def timer(dev):
 sync(dev);return time.perf_counter()
def metrics(dev):
 return dict(device=torch.cuda.get_device_name() if dev=='cuda' else 'CPU',peak_MB=torch.cuda.max_memory_allocated()/1e6 if dev=='cuda' else None)
def write_result(name,dev,rec):
 save(B/'raw'/f'{name}-{dev}.json',dict(**rec,**metrics(dev)))
 print(name,dev,{k:v for k,v in rec.items() if not isinstance(v,list)},flush=True)
