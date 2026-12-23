from backbone import *
names=[f'I{x:02d}' for x in range(1,21)]
def main(dev,which):
 torch.set_num_threads(1);random.seed(61067);torch.manual_seed(61067)
 if dev=='cuda':
  torch.backends.cuda.matmul.fp32_precision='ieee'
  assert '4090' in torch.cuda.get_device_name()
 m,capture,*_=model(dev)
 # locally clear the single passive recorder to avoid retaining any gradient graph
 m.head._forward_pre_hooks.clear()
 kv=packed(m,dev,6)
 ds=torch.load(B/'raw/inputs.pt',map_location=dev,weights_only=True)
 def take(j,t):
  return ds['x'][j,:t],ds['prop'][j],ds['sym'][j]
 def loss(z,y):return F.cross_entropy(z.flatten(0,-2),y.flatten(),ignore_index=-100)
 q=take(slice(192,198),48)
 with torch.no_grad():
  ref,ctx=full(m,kv,Edit(),*q)
  native=float((ref-ds['base'][192:198,:48]).abs().max())
  assert native<.0003,native
  valid=ds['y'][192:]
  base=float(loss(ds['base'][192:],valid))
 print('base',base,native,flush=True)
 for n in which or ['mle']+names:
  random.seed(61067);torch.manual_seed(61067)
  if dev=='cuda':torch.cuda.reset_peak_memory_stats()
  a=make(n).to(dev)
  if hasattr(a,'prepare'):
   with torch.no_grad():a.prepare(kv)
  opt=torch.optim.AdamW(a.parameters(),lr=.0005)
  tr=[];fw=bw=0.
  for i in range(24 if dev=='cuda' else 2):
   j=slice(8*i,8*i+8) if dev=='cuda' else slice(2*i,2*i+2)
   t=128 if dev=='cuda' else 64
   x,p,s=take(j,t);y=ds['y'][j,:t]
   a.offset=(i*8)%6
   opt.zero_grad();start=timer(dev);z,c=full(m,kv,a,x,p,s)
   ce1=loss(z,y);l=a.objective(ce1,c,y,m);fw+=timer(dev)-start
   start=timer(dev);l.backward()
   norm=nn.utils.clip_grad_norm_(a.parameters(),1,error_if_nonfinite=True)
   assert norm>0 and torch.isfinite(l) and all(t.grad is not None for t in a.parameters()),(n,norm)
   opt.step();bw+=timer(dev)-start
   tr.append([float(l.detach()),float(ce1.detach()),float(norm)])
   del z,c,l,ce1
  a.eval();a.offset=0
  with torch.no_grad():
   z,c=full(m,kv,a,*q)
   altered=[i for i in range(1,9) if float((ctx.hist[i]-c.hist[i]).abs().max())>1e-5]
   assert altered and min(altered)<8,(n,altered)
   # Test lane symmetry breaking with identical input on all slots.
   replicas=[p[:1].expand_as(p).contiguous() for p in q]
   replica_logits=full(m,kv,a,*replicas)[0]
   spread=float((replica_logits[1:]-replica_logits[:1]).abs().max())
   if n!='mle':assert spread>1e-6,(n,spread)
   connect(kv,a)
   kv.prefill(q[1],q[2])
   one=torch.cat([kv.step(t,q[0][:,t:t+1]) for t in range(48)],1)
   step=float((z-one).abs().max())
   assert step<.0005,(n,step)
   changed=q[0].clone();changed[:,32:]=5
   z2,_=full(m,kv,a,changed,q[1],q[2])
   leak=float((z2[:,:32]-z[:,:32]).abs().max());assert leak<.0002,(n,leak)
   nll=None
   if dev=='cuda':
    # Matched teacher forcing, no sampled tokens. Integrate over all lane assignments.
    by_lane=[]
    for offset in range(6):
     a.offset=offset
     vals=torch.cat([full(m,kv,a,*take(slice(j,j+8),128))[0] for j in range(192,256,8)])
     by_lane.append(float(loss(vals,valid)))
    nll=sum(by_lane)/6;a.offset=0
    save(B/'raw'/f'{n}-lane-nll.json',by_lane)
    torch.save(a.state_dict(),B/'raw'/f'{n}.pt')
   assert all(u.grad is None for u in m.parameters())
   rec=dict(lane_spread=spread,params=sum(p.numel() for p in a.parameters()),steps=len(tr),forward_s=fw,backward_s=bw,nll=nll,base=base,original_error=native,inc_error=step,leak=leak,changed_layers=altered,readout_frozen=True,trajectory=tr,**metrics(dev))
   save(B/'raw'/f'{n}-{dev}.json',rec)
   print(n,dev,nll,rec['params'],altered[0],step,round(fw+bw,2),flush=True)
if __name__=='__main__':main(sys.argv[1],sys.argv[2:])

