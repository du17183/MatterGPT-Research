from core import *
def main():
 torch.manual_seed(59001);torch.set_num_threads(2)
 ds=torch.load(B/'raw/frozen.pt',map_location='cpu',weights_only=True)
 def fitted(n):
  a=get(n,ds['w'])
  a.load_state_dict(torch.load(B/'raw'/f'{n}.pt',map_location='cpu',weights_only=True))
  return a.eval()
 x=ds['x'][192:194,:22];w=ds['w'];checks={}
 for n in [f'I{i:02d}' for i in [1,2,3,4,5,6,7,8,9,10,13,14,18,19,20]]:
  a=fitted(n)
  with torch.no_grad():
   h=a(x);p=torch.randperm(x.shape[1])
   e=(h[:,p]-a(x[:,p])).abs().max().item()
   assert e<.0002 and torch.isfinite(h).all()
   checks[n]=dict(step_permutation_max=e)
   if n=='I04':
    c=.65*a.rec/a.rec.abs().sum(0,keepdim=True).clamp_min(1)
    v=a.fixed(x);err=(v-(a.enc(x)+v@c).tanh()).abs().max().item()
    assert c.abs().sum(0).max()<.651 and err<1e-4
    checks[n].update(fixedpoint_error=err)
   if n=='I13':
    zm=F.linear(x,a.w).unsqueeze(-2)+.1*a.exp(x).unflatten(-1,(3,N))
    ref=(zm.softmax(-1)*a.mix(x).softmax(-1).unsqueeze(-1)).sum(-2)
    assert torch.allclose(h.exp(),ref,atol=1e-5)
    checks[n].update(marginal_max=float((h.exp()-ref).abs().max()))
   if n=='I14':
    a.shift.weight.zero_();assert torch.equal(a(x),F.linear(x,a.w));checks[n].update(zero_shift_identity=True)
   if n=='I19':
    sizes=[a.code(t.weight).unique().numel() for t in (a.a,a.b)]
    assert sizes==[3,3];checks[n].update(cardinality=sizes)
 # PCGrad leaves a non-conflicting batch unchanged. Inspect all training batches at the initial state.
 a=get('I06',w);delta=[]
 for j in range(0,192,8):
  sl=slice(j,j+8);y=ds['y'][sl];r=ds['role'][sl];z=a(ds['x'][sl])
  l=a.loss(ds['x'][sl],y,r,z);v=average(ce(z,y),y)
  grad=lambda u:torch.autograd.grad(u,a.w,retain_graph=True)[0]
  delta.append((grad(l)-grad(v)).norm().item())
 # Force opposing updates in a two-token mathematical unit test, never used in fitting.
 u=torch.zeros(1,2,512);u[:,:,0]=1;target=torch.tensor([[1,2]])
 z=a(u);t=a.loss(u,target,torch.tensor([[1,2]]),z);reg=average(ce(z,target),target)
 toy=(grad(t)-grad(reg)).norm().item()
 assert toy>0
 checks['I06'].update(initial_batch_gradient_deltas=delta,observed_nonzero=sum(d>0 for d in delta),synthetic_test_gradient_delta=toy)
 save(B/'raw/invariants.json',checks)
 print(len(checks),'head tests passed',checks['I04'],checks['I06'],checks['I13'],checks['I14'],checks['I19'])
if __name__=='__main__':main()
