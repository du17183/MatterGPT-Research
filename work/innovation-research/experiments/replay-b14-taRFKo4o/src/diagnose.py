"""Post-hoc proper score diagnostic. No fitting, generation, holdout or reconstruction."""
from flow14 import *
from collections import defaultdict
import statistics
torch.set_num_threads(4)
Z=B/'results'
data=[x[4000:] for x in load_data('cpu')]
assert len(data[0])==256
records=[]
with torch.inference_mode():
 for sd in CFG['seeds']:
  model=GraphFlow('A3')
  model.load_state_dict(torch.load(M/f'A3-{sd}.pt',map_location='cpu',weights_only=True)['model']);model.eval()
  for frac in [0.,.5,.95]:
   rng=torch.Generator().manual_seed(140601)
   for i in range(0,256,16):
    n,e,ph,y=[x[i:i+16] for x in data]
    _,tape,src,_=noises(y,rng);t=torch.full((len(n),),frac)
    m=model.valid(n);x=torch.where(tape[:,:,:1]<frac,y,src)&m
    out=model(n,e,ph,x,t,torch.ones_like(e))
    a,u=model.distributions(out.double())
    bits=(u.exp()@model.bits.double()).flatten(-2)
    p=(bits.gather(-1,model.inverse.expand_as(bits))*a.exp().unsqueeze(-1)).sum(-2)
    assert ((p-model.marginals(out).double()).abs()<2.e-6).all()
    product_nll=-torch.where(m,torch.where(y,p,1-p).clamp_min(1e-300).log(),0.).sum(-1)
    joint_nll=-model.logprob(out.double(),y)
    assert torch.isfinite(joint_nll).all() and torch.isfinite(product_nll).all()
    for j in range(len(n)):
     for label,cond in [('all',m.any(-1)),('zero',m.any(-1)&(y.sum(-1)==0)),('single',y.sum(-1)==1),('multi',y.sum(-1)>1)]:
      select=cond[j]
      records.append(dict(seed=sd,t=frac,index=i+j,group=label,count=int(select.sum()),joint_nll=joint_nll[j][select].sum().item(),prod_nll=product_nll[j][select].sum().item()))
dumpcsv(Z/'posterior_rows.csv',records)
agg=[]
for s,t,grp in sorted({(r['seed'],r['t'],r['group']) for r in records}):
 ss=[r for r in records if (r['seed'],r['t'],r['group'])==(s,t,grp)]
 nn=sum(r['count'] for r in ss)
 joint=sum(r['joint_nll'] for r in ss)/nn
 prod=sum(r['prod_nll'] for r in ss)/nn
 agg.append(dict(seed=s,t=t,group=grp,count=nn,nll_joint=joint,nll_product=prod,saving_nats=prod-joint))
dumpcsv(Z/'posterior.csv',agg)
xs=list(rows(Z/'pools.csv'))
pp=[]
for target in sorted({z['target'] for z in xs}):
 for seed in CFG['seeds']:
  group={x['arm']:x for x in xs if x['target']==target and int(x['seed'])==seed}
  assert len(group)==6
  pp.append(dict(target=target,seed=seed,**{a:int(group[a]['unique']) for a in CFG['live']},**{'A3_minus_'+a:int(group['A3']['unique'])-int(group[a]['unique']) for a in CFG['live'] if a!='A3'}))
dumpcsv(Z/'paired_compositions.csv',pp)
b=list(rows(Z/'blocks.csv'))
table=[]
for block,k in sorted({(z['block'],z['k']) for z in b}):
 group={x['arm']:x for x in b if x['block']==block and x['k']==k}
 table.append(dict(block=block,seed=group['A3']['seed'],**{a:float(group[a]['rate']) for a in CFG['live']},**{'A3_pct_vs_'+a:100*(float(group['A3']['rate'])/float(group[a]['rate'])-1) for a in CFG['live'] if a!='A3'}))
dumpcsv(Z/'paired_rates.csv',table)
print('OK. CPU conditional scores only.')
