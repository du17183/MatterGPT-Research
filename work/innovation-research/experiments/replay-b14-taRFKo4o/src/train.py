from flow14 import *
import time,platform,gc
torch.set_num_threads(1)
start=time.perf_counter()
dev='cuda:0'
assert torch.cuda.is_available() and '4090' in torch.cuda.get_device_name(0)
torch.set_float32_matmul_precision('high')
device=torch.cuda.get_device_name(0)
save(R/'gpu.json',dict(device=device,cuda=torch.version.cuda,torch=torch.__version__,python=sys.version))
data=load_data(dev)
def run(arm,seed):
 dest=M/f'{arm}-{seed}.pt';history=R/f'train-{arm}-{seed}.json'
 if dest.is_file():
  assert history.is_file() and read(history)['sha']==sha(dest.read_bytes());return
 gc.collect();torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats()
 torch.manual_seed(seed)
 model=GraphFlow(arm)
 init=hashlib.sha256()
 for name,p in model.named_parameters():
  if not name.startswith('head.'):init.update(p.detach().numpy().tobytes())
 model=model.to(dev);params=sum(p.numel() for p in model.parameters())
 opt=torch.optim.AdamW(model.parameters(),lr=CFG['lr'],betas=(.9,.98),weight_decay=CFG['weight_decay'],fused=True)
 rng=torch.Generator(device=dev).manual_seed(seed*100+21)
 S=CFG['updates'];b=CFG['batch'];count=CFG['samples']
 seq=torch.cat([torch.randperm(count,generator=rng,device=dev) for _ in range(math.ceil(S*b/count))])[:S*b].reshape(S,b)
 torch.cuda.synchronize();began=time.perf_counter();updates=[];full=[];durval=0.;maxgrad=torch.zeros((),device=dev)
 for step,ids in enumerate(seq,1):
  pos=max(0,step-CFG['warmup'])/(S-CFG['warmup'])
  lr=CFG['lr']*min(1.,step/CFG['warmup'])*(.55+.45*math.cos(math.pi*pos))
  opt.param_groups[0]['lr']=lr
  a=[v[ids] for v in data]; y=a[3]
  opt.zero_grad(set_to_none=True)
  with torch.autocast('cuda',dtype=torch.bfloat16):
   loss=model.loss(*a,*noises(y,rng))
  loss.backward()
  norm=nn.utils.clip_grad_norm_(model.parameters(),CFG['clip'],foreach=True)
  maxgrad=torch.maximum(maxgrad,norm);opt.step()
  full.append(torch.stack([loss.detach(),norm.detach()]))
  if step in (1,100) or step%400==0 or step==S:
   torch.cuda.synchronize();at=time.perf_counter()
   if at-start>CFG['train_ceiling_s']-10:raise RuntimeError('time limit')
   a=torch.stack(full[-min(step,400):])
   assert torch.isfinite(a).all() and torch.isfinite(maxgrad)
   valrng=torch.Generator(device=dev).manual_seed(142013)
   val=[]
   with torch.no_grad(),torch.autocast('cuda',dtype=torch.bfloat16):
    for ix in range(count,len(data[0]),b):
     batch=[v[ix:ix+b] for v in data];val.append(model.loss(*batch,*noises(batch[-1],valrng)))
   val_loss=float(torch.stack(val).mean());assert math.isfinite(val_loss)
   train_loss=float(a[:,0].mean())
   durval+=time.perf_counter()-at
   updates.append(dict(step=step,loss=train_loss,val=val_loss,maxgrad=float(maxgrad),lr=lr,elapsed=time.perf_counter()-began))
   print(arm,seed,step,round(train_loss,6),round(val_loss,6),round(updates[-1]['elapsed'],2),flush=True)
 torch.cuda.synchronize();elapsed=time.perf_counter()-began
 np.save(R/f'curve-{arm}-{seed}.npy',torch.stack(full).cpu().numpy())
 tensor=seq.cpu().numpy()
 torch.save(dict(model=model.state_dict(),arm=arm,seed=seed,config_sha=sha((C/'protocol.json').read_bytes())),dest)
 n=data[0].ne(0).sum(1)[seq].long();p=n*(n+1)//2
 d=CFG['width'];depth=CFG['depth'];m=230
 # 2 FLOPs per MAC. Dense attention, projections, input and output. Backward ratio ~2.
 fwd=depth*(20*m*d*d+4*m*m*d)+2*210*d*(3*d+55+(219 if arm=='A3' else 27))+2*d*(13+d)
 stats=dict(arm=arm,seed=seed,params=params,history=updates,steps=S,batch=b,train_s=elapsed-durval,train_val_s=elapsed,
  peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved(),examples=int(seq.numel()),
  pair_states=int(p.sum()),bits=int((p*27-14*n).sum()),padded_sequence_tokens=S*b*m,flops_estimate=3*fwd*S*b,
  order_sha=sha(tensor.tobytes()),body_sha=init.hexdigest(),sha=sha(dest.read_bytes()))
 save(history,stats)
 print('saved',dest.name,stats['sha'],elapsed,flush=True)
for i,sd in enumerate(CFG['seeds']):
 for arm in (CFG['arms'] if i==0 else list(reversed(CFG['arms']))):run(arm,sd)
print('training done',time.perf_counter()-start)
