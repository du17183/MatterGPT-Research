"""New step-zero diagnostics only. No optimizer or model changes."""
from objectives import *
import hashlib,json,importlib.util,time,csv,statistics
from torch.nn import functional as F
start=time.perf_counter()
def read(p):return json.loads(p.read_bytes())
assert read(B/'raw/recheck.json')['checks']['passed']==60000
assert max(v['grad_error'] for v in read(B/'raw/cpu_parity.json').values())<1e-8
assert '4090' in torch.cuda.get_device_name()
torch.set_num_threads(2)
torch.backends.cuda.matmul.fp32_precision='ieee'
asset=B.parents[3]/'slices-inverse-generation/local_runs/run-fetch-resumed/assets'
modelpath=asset/'SLICES-v4.0.2/MatterGPT/1_train_generate/model.py'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(modelpath)=='706e9651c0bf704d001d508593deec5cb0b85416605f2553738e3bf7745464cc'
spec=importlib.util.spec_from_file_location('matter12',modelpath);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
crystals=('triclinic','monoclinic','orthorhombic','tetragonal','trigonal','hexagonal','cubic')
split=read(B/'data/split.json');idx=split['train4k']+split['validation'];assert len(set(idx))==4256
rows=[json.loads(s) for s in (B/'data/views.jsonl').open()]
def stamp(m):
 h=hashlib.sha256()
 for p in m.parameters():h.update(p.detach().cpu().numpy().tobytes())
 return h.hexdigest()
def create(seed):
 torch.manual_seed(seed)
 old=seed==9301
 conf=mod.MatterGPTConfig(vocab_size=183,block_size=415,n_layer=8 if old else 4,n_head=8 if old else 4,n_embd=512 if old else 128,sym_dim=7,num_props=1,use_flash_attn=False)
 m=mod.MatterGPT(conf)
 if old:
  cp=asset/'weights/mattergpt-p115-mle-seed9301-step2000.pt'
  assert sha(cp)=='f3714a035ae043cdc678cd1d0579df5e3428f235eb08acc64dcdc170bb14d191'
  weights=torch.load(cp,map_location='cpu',weights_only=True)['model']
  m.load_state_dict({k.removeprefix('base.'):v for k,v in weights.items()},strict=True)
 else:
  dest=B/f'weights/init-{seed}.pt'
  if not dest.exists():torch.save(m.state_dict(),dest)
  assert all(torch.equal(t,m.state_dict()[k]) for k,t in torch.load(dest,map_location='cpu',weights_only=True).items())
 return m.eval().cuda()
def scores(model,ii):
 v=[rows[i] for i in ii]
 seq=[s for r in v for s in r['views']]; L=max(map(len,seq))
 x=torch.tensor([s+[39]*(L-len(s)) for s in seq],device='cuda')
 lengths=torch.tensor([len(s)-1 for s in seq],device='cuda')
 prompt=torch.tensor([r['prompt']-1 for r in v],device='cuda').repeat_interleave(3)
 sym=F.one_hot(torch.tensor([crystals.index(r['system']) for r in v],device='cuda'),7).float().repeat_interleave(3,0)
 prop=torch.tensor([[r['energy']] for r in v],device='cuda').repeat_interleave(3,0)
 y=model(x[:,:-1],prop=prop,sym=sym)[0]
 ll=y.log_softmax(-1).gather(-1,x[:,1:,None]).squeeze(-1).double()
 j=torch.arange(L-1,device='cuda')[None,:]
 ll=ll*(j<lengths[:,None])
 a=ll.sum(-1).reshape(-1,3)
 b=(ll*(j>=prompt[:,None])).sum(-1).reshape(-1,3)
 assert torch.isfinite(a).all()
 return a,b
def stat(a):
 p=a.softmax(-1);t=p.sort(descending=True).values
 return torch.cat([a,a.logsumexp(-1,keepdim=True),t[:,:2],1/p.square().sum(-1,keepdim=True),p[:,0:1]],1)
def gradients(m,a):
 # Compare the actual full parameter gradients without calling an optimizer.
 t=tuple(m.parameters())
 def grad(z):return torch.cat([v.detach().flatten() for v in torch.autograd.grad(z,t,retain_graph=True)])
 g=grad(loss(a,'M3'));ref=grad(p252(a.flatten(),'E3'))
 print('E3 = M3',float((g-ref).abs().max()),float((g-ref).norm()/g.norm()),flush=True)
 assert g.isfinite().all() and torch.equal(g,ref)
 scores={'norm':g.norm().item(),'max_grad_diff_E3':float((g-ref).abs().max())}
 for other in ['M2','hard']:
  b=grad(loss(a,other));scores[other]=dict(cos=F.cosine_similarity(g,b,dim=0).item(),relative_l2=float((g-b).norm()/g.norm()))
 return scores
def run(seed):
 begin=time.perf_counter();torch.cuda.reset_peak_memory_stats();m=create(seed)
 h=stamp(m);means={}
 torch.use_deterministic_algorithms(True)
 with torch.nn.attention.sdpa_kernel(torch.nn.attention.SDPBackend.MATH):
  a,b=scores(m,split['validation'][:16]);comp=parity(a);diff=gradients(m,a)
 torch.use_deterministic_algorithms(False)
 del a,b
 ordered=sorted(idx,key=lambda i:len(rows[i]['views'][0]))
 with torch.no_grad():
  for j in range(0,len(idx),16):
   take=ordered[j:j+16];a,b=scores(m,take)
   temp=torch.cat([stat(a),stat(b)],1).tolist()
   for i,v in zip(take,temp):means[i]=v
 names=['orig','alt1','alt2','logZ','max_weight','second','ess','base_weight']
 with (B/f'raw/probe-{seed}.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['group','row','fold','tokens']+names+['conditional_'+k for k in names])
  for j,i in enumerate(idx):
   w.writerow([rows[i]['group'],i,'validation' if j>=4000 else ('1k' if j<1000 else '4k_extra'),len(rows[i]['views'][0])-1,*means[i]])
 out={}
 for k in ['train1k','train4k','validation']:
  v=torch.tensor([means[i] for i in split[k]],dtype=torch.float64)
  out[k]=dict(n=len(v),ESS=v[:,6].mean().item(),secondary_gt_001=int((v[:,5]>.001).sum()),maximum=v[:,4].mean().item(),original_wins=int((v[:,:3].argmax(1)==0).sum()),max_prompt_weight_delta=(v[:,4]-v[:,12]).abs().max().item(),mean_logZ=float(v[:,3].mean()),mean_nll=float(-v[:,:3].mean()),tokens=sum((len(rows[i]['views'][0])-1)*3 for i in split[k]))
 assert stamp(m)==h and all(p.grad is None for p in m.parameters())
 print(seed,diff,out['train4k'],flush=True)
 return dict(data=out,parameters=sum(p.numel() for p in m.parameters()),weight_sha_pre_post=h,wall_seconds=time.perf_counter()-begin,peak_MB=torch.cuda.max_memory_allocated()/1e6,probe=diff,parity=comp)
result={k:run(k) for k in (12031,12047,9301)}
(B/'raw/gpu_diagnostic.json').write_text(json.dumps(dict(gpu=torch.cuda.get_device_name(),torch=torch.__version__,model_sha=sha(modelpath),runs=result,elapsed=time.perf_counter()-start,optimizer_steps=0),indent=2))
