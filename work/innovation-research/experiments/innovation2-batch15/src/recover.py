"""Audit previously recorded samples only. Calls the unmodified Batch14 method with a passive hook."""
from common15 import *
from flow14 import *
torch.set_num_threads(1)
torch.backends.cuda.matmul.fp32_precision='ieee'
assert '4090' in torch.cuda.get_device_name()
data=np.load(D/'samples.npz')
timeline=[];outputs=[]
for k,sd in enumerate(CFG['seeds']):
 g=torch.Generator(device='cuda').manual_seed(sd*100+21)
 ids=torch.cat([torch.randperm(4000,device='cuda',generator=g) for _ in range(39)])[:153600].reshape(4800,32).cpu().numpy()
 n=np.count_nonzero(data['nodes'],axis=1)[ids];p=n*(n+1)//2
 for a in CFG['arms']:
  rec=read(R/f'train-{a}-{sd}.json')
  assert rec['order_sha']==sha(ids.tobytes()) and rec['pair_states']==int(p.sum()) and rec['bits']==int((p*27-14*n).sum())
 timeline.append(dict(seed=sd,order=sha(ids.tobytes()),pairs=int(p.sum()),bits=int((p*27-14*n).sum()),counts=Counter(map(int,np.bincount(ids.ravel())))))
 np.save(L/f'training-ids-{sd}.npy',ids)
save(J/'order.json',timeline)
print(timeline)
for ai in ['A3','A3m','A2']:
 for k,sd in enumerate(CFG['seeds']):
  name='A3' if ai=='A3m' else ai
  model=GraphFlow(name)
  model.load_state_dict(torch.load(M/f'{name}-{sd}.pt',weights_only=True,map_location='cpu')['model'])
  model.cuda().eval()
  for block in range(3):
   dest=R/f'live-{block}-{k}-{ai}-generate'
   for i,t in enumerate(read(C/f'roster-{block}.json')):
    v=read(dest/f'proposal-ledger/{i:03d}.json')['proposals'];tape=v[0]['sampling_seed']
    atoms=[x for x in t['raw'].split() if x in EL]
    node=torch.tensor([[ST[x] for x in atoms]]*6,device='cuda')
    en=torch.full((6,),t['property'],device='cuda');ph=phases(torch.full((6,),PHASES.index(t['phase']),device='cuda'))
    allx=[];scores=[]
    def record(mod,args,out):
     allx.append(args[3].detach());scores.append(out.detach())
    h=model.register_forward_hook(record)
    with torch.inference_mode():
     final=model.generate(node,en,ph,32,tape,ai=='A3m')
     h.remove()
     assert len(allx)==32
     states=torch.stack(allx+[final])
     codes=(states.int()*(1<<torch.arange(27,device='cuda',dtype=torch.int32))).sum(-1).int().cpu().numpy()
     y=np.asarray([encode(j['slices'])[2] for j in v])
     matched=(codes[-1]==y).all(-1)
     # Probability of isolation at final step, conditional on actual state at step 31 (all pairs updated).
     logits=scores[-1]
     if name=='A3':
      mix,lp=model.distributions(logits.double())
      none=torch.logsumexp(mix+lp[...,0].sum(-1),-1).exp()
      marg=model.marginals(logits).double()
     else:marg=logits.double().sigmoid()*model.valid(node)
     prod=(1-marg).prod(-1)
     n=len(atoms);p=codes.shape[-1]
     np.savez_compressed(L/f'trace-{ai}-{k}-{block}-{i}.npz',graphs=codes,p0_joint=(none if name=='A3' else prod).cpu().numpy(),p0_product=prod.cpu().numpy(),expected=marg.sum(-1).cpu().numpy(),match=matched,tape=tape)
     outputs.append(dict(arm=ai,k=k,block=block,i=i,seed=tape,matches=int(matched.sum()),n=n))
  print(ai,sd,'done',sum(v['matches'] for v in outputs))
dumpcsv(J/'trace_match.csv',outputs)
print('matched',sum(v['matches'] for v in outputs),'of',len(outputs)*6)
