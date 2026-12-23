from common15 import *
from flow14 import *
torch.set_num_threads(4)
d=[a[4000:] for a in load_data('cpu')]
base={(int(r['seed']),float(r['t']),int(r['index']),r['group']):r for r in rows(B/'results/posterior_rows.csv')}
rec=[];err=0;norm=0
with torch.inference_mode():
 for sd in CFG['seeds']:
  models=[]
  for name in ('A3','A2'):
   model=GraphFlow(name);model.load_state_dict(torch.load(M/f'{name}-{sd}.pt',map_location='cpu',weights_only=True)['model']);models.append(model.eval())
  m,f=models
  for t in [0.,.5,.95]:
   rng=torch.Generator().manual_seed(140601)
   for off in range(0,256,16):
    n,en,ph,y=[a[off:off+16] for a in d]
    _,tape,src,_=noises(y,rng);time=torch.full_like(en,t)
    mask=m.valid(n);x=torch.where(tape[:,:,:1]<t,y,src)&mask
    val=m(n,en,ph,x,time,torch.ones_like(en)).double()
    a,s=m.distributions(val)
    norm=max(norm,float((s.exp().sum(-1)-1).abs().max()),float((a.exp().sum(-1)-1).abs().max()))
    joint=-m.logprob(val,y)
    # Marginalise the 8 patterns along each of the three axes for every position separately.
    p=torch.zeros_like(y,dtype=torch.float64)
    for ax in range(3):
     for k in range(3):
      p[:,:,m.lines[ax,:,k]]+=a[:,:,ax,None].exp()*s[:,:,ax,:,m.bits[:,k]==1].exp().sum(-1)
    assert torch.isclose(p,m.marginals(val.float()).double(),atol=2e-6).all()
    product=-torch.where(mask,torch.where(y,p,1-p).clamp_min(1e-300).log(),0.).sum(-1)
    if t==0:
     point=f(n,en,ph,x,time,torch.ones_like(en)).double()
     std=(torch.nn.functional.binary_cross_entropy_with_logits(point,y.double(),reduction='none')*mask).sum(-1)
    for i in range(len(n)):
     for label,choose in [('all',mask[i].any(-1)),('multi',y[i].sum(-1)>1)]:
      j=float(joint[i,choose].sum());v=float(product[i,choose].sum());b=base[sd,t,off+i,label]
      assert int(choose.sum())==int(b['count'])
      err=max(err,abs(j-float(b['joint_nll'])),abs(v-float(b['prod_nll'])))
      rec.append(dict(seed=sd,t=t,index=off+i,group=label,count=int(choose.sum()),A3=j,A3m=v,A2=float(std[i,choose].sum()) if t==0 else None))
assert norm<1e-12 and err<1e-6,(norm,err)
dumpcsv(J/'nll_samples.csv',rec)
out=[]
for sd in CFG['seeds']:
 for t in [0.,.5,.95]:
  for group in ('all','multi'):
   r=[a for a in rec if a['seed']==sd and a['t']==t and a['group']==group]
   y=[a['count'] for a in r]
   for v in (['A3m','A2'] if not t else ['A3m']):
    x=[a[v]-a['A3'] for a in r]
    lo,hi=bootstrap(x,y)
    out.append(dict(seed=sd,t=t,events=group,ref=v,graphs_nonempty=sum(j>0 for j in y),n=sum(y),A3_per_pair=sum(a['A3'] for a in r)/sum(y),saving=sum(x)/sum(y),lo=lo,hi=hi))
dumpcsv(J/'nll.csv',out)
save(J/'nll_checks.json',dict(normalization=norm,max_old_error=err))
print('normalized',norm,'error',err)
