from core import *
from risk import estimate
names=[f'I{x:02d}' for x in range(1,21)]
def fit(name,dev,ds):
 torch.manual_seed(59001)
 if dev=='cuda':torch.cuda.reset_peak_memory_stats()
 steps=2 if dev=='cpu' else 24
 if name in names[14:17]:
  return estimate(name,dev,steps)
 if name in names[10:12]:return loadmod(name).unit(dev)
 w=ds['w'];a=get(name,w).to(dev);start=timer(dev)
 with torch.no_grad():a.prepare(ds)
 prepare=timer(dev)-start
 opt=a.optimizer() if hasattr(a,'optimizer') else torch.optim.AdamW(a.parameters(),lr=.0005)
 fw=bw=0.;losses=[];grad=[];desc=[];trajectory=[]
 for i in range(steps):
  j=slice(8*i,8*(i+1));x,y,r=[ds[k][j] for k in ['x','y','role']]
  opt.zero_grad();t=timer(dev);z=a(x);assert z.shape==(*x.shape[:-1],N)
  loss=a.loss(x,y,r,z);fw+=timer(dev)-t
  if i==0:
   dz=torch.autograd.grad(loss,z,retain_graph=True)[0]
   desc=float((dz[y>=0].gather(1,y[y>=0][:,None])<0).float().mean())
   assert desc>.85
  t=timer(dev);loss.backward()
  norm=nn.utils.clip_grad_norm_(a.parameters(),1,error_if_nonfinite=True)
  assert norm>0 and all(p.grad is not None for p in a.parameters())
  opt.step();bw+=timer(dev)-t
  losses.append(float(loss.detach()));grad.append(float(norm))
 t=timer(dev)
 if hasattr(a,'optimize'):trajectory=a.optimize(w,ds)
 search=timer(dev)-t
 a.eval()
 with torch.no_grad():
  x,y=ds['x'][192:],ds['y'][192:]
  t=timer(dev);z=a(x);duration=timer(dev)-t
  new=average(ce(z,y),y);base=average(ce(F.linear(x,w),y),y)
  assert torch.isfinite(z).all()
  err=float((a(x[0,:5])-z[0,:5]).abs().max())
  assert err < 2.e-4,err
 if dev=='cuda':torch.save(a.state_dict(),B/'raw'/f'{name}.pt')
 return dict(steps=steps,params=sum(p.numel() for p in a.parameters()),loss=losses,grad=grad,desc=desc,prepare_s=prepare,forward_s=fw,backward_s=bw,validation_s=duration,trajectory=trajectory,search_s=search,base=float(base),nll=float(new),online_error=err)
def main(dev,which):
 torch.set_num_threads(2)
 if dev=='cuda':assert '4090' in torch.cuda.get_device_name()
 ds=torch.load(B/'raw/frozen.pt',map_location=dev,weights_only=True)
 for name in which or ['mle']+names:
  rec=fit(name,dev,ds);write_result(name,dev,rec)
  if dev=='cuda':torch.cuda.empty_cache()
if __name__=='__main__':main(sys.argv[1],sys.argv[2:])
