from core import *
from fit import names
def main():
 torch.set_num_threads(1)
 ds=torch.load(B/'raw/frozen.pt',weights_only=True,map_location='cpu')
 x,y,r=(ds[k][:3] for k in ['x','y','role'])
 checks={}
 for n in ['mle']+names:
  if n in ('I11','I12','I15','I16','I17'):continue
  a=get(n,ds['w'])
  a.load_state_dict(torch.load(B/'raw'/f'{n}.pt',weights_only=True,map_location='cpu'))
  state=a(x)
  ref=state.detach()
  unroll=torch.stack([a(x[:,j]) for j in range(x.shape[1])],dim=1).detach()
  err=float((unroll-ref).abs().max())
  assert err<1e-4 and torch.isfinite(ref).all()
  torch.manual_seed(153);loss=a.loss(x,y,r,state);loss.backward()
  squared=sum(p.grad.square().sum().item() for p in a.parameters())
  assert squared>0 and math.isfinite(squared)
  with torch.no_grad():
   for p in a.parameters():p.add_(p.grad,alpha=-1e-3)
   torch.manual_seed(153);after=a.loss(x,y,r,a(x))
   assert after<=loss+1e-6
  checked=None
  if n in names[5:10]:
   zz=(state.detach()*80).requires_grad_()
   val=a.loss(x,y,r,zz)
   g=torch.autograd.grad(val,zz)[0]
   assert torch.isfinite(g).all() and torch.isfinite(val)
   checked=float(g.abs().max())
  checks[n]=dict(max_abs=err,grad2=squared,before=float(loss.detach()),after=float(after),stress_peak=checked)
 save(B/'raw/readout-checks.json',checks);print('verified',len(checks))
if __name__=='__main__':main()
