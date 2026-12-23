"""Frozen P116+B2 inference. Local paths, strict original state, no training."""
import time,os,sys,json,hashlib,ast
from pathlib import Path
from collections import Counter
import numpy as np, torch
from b2_prompt import PromptCache,ScopedScheduler
from inference.scheduler_interface import SchedulerConfig
from request_state_manager import stream
from constraints import Grammar
import mask30,model
from mask30 import Masks,Prefix
from io111 import save,read,emit,sha
A,U,V,T=[Path(os.environ[k]) for k in ('A','U','V','T')]
def bring(n,name,nodes):
 p=next(A.glob('P%d_*/src/%s.py'%(n,name)))
 x=[u for u in ast.parse(p.read_bytes()).body if getattr(u,'name',None) in nodes];assert len(x)==len(nodes)
 exec(compile(ast.Module(body=x,type_ignores=[]),str(p),'exec'),globals())
bring(115,'generate115',['EntireVocabulary','CheckedPrompt','B2Unmasked'])
bring(116,'run116_aligned',['fixed_group_exact','same_prefix'])
bring(112,'comb112',['dense_check'])
lk=read(T/'config/lock.json');jobs=read(T/'config/jobs.json')
assert len(jobs)==288
cfg=lk['config']['service'];v=next(A.glob('P100_*/manifests/vocabulary.json'))
assert sha(v)==cfg['vocabulary_sha256'] and sha(mask30.__file__)==cfg['c2_source_sha256']
assert sha(model.__file__)=='706e9651c0bf704d001d508593deec5cb0b85416605f2553738e3bf7745464cc'
g=Grammar(read(v));assert len(g.stoi)==183
torch.set_num_threads(1);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
torch.set_float32_matmul_precision('highest')
def load(entry,dev):
 p=next(V.glob('P93_*/runs/%d/training/MLE/step_2000.pt'%entry['training_seed']))
 assert sha(p)==entry['sha256']
 o=torch.load(p,weights_only=True,map_location='cpu')
 assert (o['arm'],o['seed'],o['step'],o['source_sha256'])==('MLE',entry['training_seed'],2000,'ec952a4de9e207b4686e3ae16f195243f64dc3b0f88ebe1108aa63aaa8f5230e')
 m=model.MatterGPT(model.MatterGPTConfig(vocab_size=183,block_size=415,n_layer=8,n_head=8,n_embd=512,sym_dim=7,num_props=1))
 assert all(k.startswith('base.') for k in o['model'])
 m.load_state_dict({k[5:]:v for k,v in o['model'].items()},strict=True)
 return m.eval().to(dev),SchedulerConfig(**(cfg|dict(checkpoint_sha256=entry['sha256'])))
def audit():
 old=read(U/'data/test/generated.json');manifest={r['request_id']:r for r in read(U/'manifests/test_requests.json')}
 assert len(manifest)==3072 and len(old)==6144
 for r in manifest.values():assert hashlib.sha256(stream(r).astype('<f8').tobytes()).hexdigest()==r['tape_sha256']
 for r in jobs:assert manifest[r['request_id']]==r
 m=Masks(g);detail=[]
 for r in old:
  assert all(v==r[k] for k,v in manifest[r['request_id']].items())
  p=Prefix(g);first='';phase='';n=0
  for j,t in enumerate(r['token_ids'][:r['logical_tokens']]):
   ids=m.allowed_ids(p,415-j)
   if t not in ids:
    if not ids and g.itos[t]=='<':first='empty';break
    first=g.itos[t];phase=p.phase;break
   p.append(g.itos[t]);n+=1
   if g.itos[t]=='<':break
  if r['policy']=='C2':assert first in ('','empty')
  detail.append(dict(id=r['record_id'],arm=r['policy'],checked=n,first_outside=first,phase=phase,status=r['terminal']))
 emit(T/'results/historical_mask.csv',detail)
 print('prefix',len(detail),Counter((a['arm'],a['phase']) for a in detail),flush=True)
 with torch.inference_mode():
  for c in lk['models']:
   z,con=load(c,'cpu')
   batch=[r for r in jobs if r['training_seed']==c['training_seed']][:20]
   checks=[]
   for cls in (B2Unmasked,ScopedScheduler):
    s=cls(z,g,con,'cpu',trace=True)
    for r in batch:s.submit_request(r)
    s.schedule_iteration();checks.append(s.trace)
   assert all(np.array_equal(checks[0][k][0],checks[1][k][0]) for k in checks[0])
   print('CPU',c['training_seed'],len(checks[0]),sum(p.numel() for p in z.parameters()),flush=True)
def run():
 dev='cuda:0';assert '4090' in torch.cuda.get_device_name()
 print(torch.__version__,torch.cuda.get_device_name(),torch.version.cuda,flush=True)
 path=T/'raw/test';path.mkdir(exist_ok=True)
 agg=[];report=[]
 for entry in lk['models']:
  seed=entry['training_seed'];batch=[r for r in jobs if r['training_seed']==seed]
  assert len(batch)==96
  z,con=load(entry,dev)
  ex=fixed_group_exact(z,g,con,batch[:20])
  for arm,cls in [('C0',B2Unmasked),('C2',ScopedScheduler)]:
   out=path/f'{seed}_{arm}.json';op=out.with_suffix('.npz')
   if not out.exists():
    s=cls(z,g,con,dev,trace=True);start=time.monotonic()
    with torch.inference_mode():
     for r in batch:s.submit_request(r)
     while s.waiting or s.active:s.schedule_iteration()
     torch.cuda.synchronize()
    wall=time.monotonic()-start
    res=s.collect_metrics();rr=res['records'];trace=s.trace
    for r in rr:
     assert r['token_ids'][:len(r['prompt'])]==r['prompt'] and r['terminal'] not in ('FAILED','TIMEOUT','CANCELLED')
     r.update(record_id=arm+':'+r['request_id'],policy=arm,rng_stream_id=r['request_id'])
     if r['terminal']!='EOS_FINISHED' or r['readout_status']!='OK':r['slices']=''
    np.savez_compressed(op,req=[k[0] for k in trace],pos=[k[1] for k in trace],logits=np.stack([v[0] for v in trace.values()]),legal=np.stack([np.isin(np.arange(183),v[3]) for v in trace.values()]),chosen=[v[4] for v in trace.values()])
    save(path/f'{seed}_{arm}.timing',dict(seconds=wall,iterations=res['iterations']));save(out,rr)
   else:
    rr=read(out);ct=np.load(op);trace={(k,int(j)):(x,None,None,tuple(np.where(a)[0]),int(d)) for k,j,x,a,d in zip(*(ct[u] for u in ['req','pos','logits','legal','chosen']))}
   with torch.inference_mode():ck=dense_check(z,g,rr,trace,count=7)
   if arm=='C0':first=dict(trace=trace,records={r['request_id']:r for r in rr})
   else:
    same=same_prefix({r['request_id']:r for r in rr},first,trace)
    print(same,flush=True)
    assert same['first']==96 and same['max_abs']<=1e-4 and same['first_top1_equal'] and same['common_legal_top1_equal']
    ck.update(same)
   cnt=read(path/f'{seed}_{arm}.timing')
   report.append(dict(seed=seed,arm=arm,elapsed=cnt['seconds'],fixed=ex,checks=ck,iterations=len(cnt['iterations']),terminal=dict(Counter(r['terminal']for r in rr))))
   print(report[-1],flush=True);agg.extend(rr)
 assert len(agg)==len(set(r['record_id']for r in agg))==576
 save(path/'generated.json',agg);save(path/'timings.json',report)
if __name__=='__main__':audit() if sys.argv[1]=='cpu' else run()
