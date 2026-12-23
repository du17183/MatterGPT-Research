"""Historical callables without running training entrypoints."""
from pathlib import Path
import sys,ast,math
import torch
B=Path(__file__).resolve().parents[1];E=B.parent;P=E.parent/'archive/project/experiments'
def past(prefix):return next(P.glob(prefix+'_*'))
sys.path[:0]=[str(past('P62')/'src'),str(past('P63')/'src')]
import loss63
src=past('P251')/'src/eaml_pilot.py'
node,=[n for n in ast.parse(src.read_bytes()).body if getattr(n,'name','')=='loss_for']
scope={'torch':torch};exec(compile(ast.Module([node],[]),str(src),'exec'),scope)
p252=scope['loss_for']
def loss(a,method,picked=None):
 # a is a matrix of complete log probabilities, with no duplicate strings
 if method=='M0':return -a[:,0].mean()
 if method=='M1':return -a.gather(1,picked[:,None]).mean()
 if method=='M2':return -a.mean()
 if method=='M3':return -a.logsumexp(-1).mean()
 if method=='hard':return -a.max(-1).values.mean()
 raise ValueError(method)
def parity(a):
 assert a.shape[1]==3
 report={}
 def cmp(label,f,g):
  x,y=f(),g()
  gx,gy=[torch.autograd.grad(t,a,retain_graph=True)[0] for t in (x,y)]
  assert torch.isfinite(gx).all() and torch.allclose(gx,gy,atol=1e-8,rtol=1e-6)
  report[label]=dict(value_error=abs(float((x-y).detach())),grad_error=float((gx-gy).abs().max()))
 for method,prior in [('M2','E2'),('M3','E3'),('hard','E7')]:
  cmp(prior,lambda:loss(a,method),lambda:p252(a.flatten(),prior))
 pick=torch.arange(len(a),device=a.device)%3
 for method,prior in [('M0','E6'),('M1','E1')]:
  idx=pick if method=='M1' else pick*0
  cmp(prior,lambda:loss(a,method,pick),lambda:p252(a.gather(1,idx[:,None]).expand(-1,3).flatten(),prior))
 pair=a[:,:2];lengths=torch.ones_like(pair)
 for method,prior in [('M2','A2'),('M3','A5')]:
  cmp(prior,lambda:loss(pair,method)+(math.log(2) if method=='M3' else 0),lambda:loss63.objective(-pair,lengths,prior))
 return report
if __name__=='__main__':
 import json
 torch.set_num_threads(1)
 x=torch.tensor([[-10.,-10.,-10.],[-2000.,-2002.,-1999.],[-13.,-800.,-901.]],dtype=torch.float64,requires_grad=True)
 check=parity(x)
 assert torch.autograd.gradcheck(lambda a:loss(a,'M3'),(x,),eps=1e-5,atol=1e-7,rtol=1e-5)
 assert all(v['value_error']<1e-8 for v in check.values())
 g=torch.autograd.grad(loss(x,'M3'),x)[0]
 assert torch.allclose(g,-x.softmax(-1)/len(x))
 # adding a common per-group log probability changes all losses equally
 b=torch.tensor([-30.,-90.,-5.])[:,None]
 assert torch.allclose(loss(x+b,'M3')-loss(x+b,'M2'),loss(x,'M3')-loss(x,'M2'))
 for tag in ['M0','M2','M3']:
  assert loss(x[:,:1],tag)==loss(x,'M0')
 (B/'raw/cpu_parity.json').write_text(json.dumps(check,indent=2))
 print(check)
