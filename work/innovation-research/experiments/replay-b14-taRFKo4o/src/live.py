"""Same C2/native replay, pool routing and publication order on all arms."""
from pathlib import Path
import sys,time
from concurrent.futures import ThreadPoolExecutor
base=Path(__file__).resolve().parents[1];exps=base.parent
sys.path[:0]=[str(exps/'innovation2-wave8/src'),str(exps/'innovation2-routing-ablation/src'),str(exps/'innovation2-wave5/src')]
from split_device import Validator
from grammar_snapshot import install
from pool_selection import publish
from time import perf_counter
def setup(arm,seed,out,v):
 global grammar,mask,Prefix
 from constraints import Grammar
 from mask30 import Masks,Prefix
 grammar=Grammar(ST);mask=Masks(grammar)
 torch.set_num_threads(1)
 torch.backends.cuda.matmul.fp32_precision='ieee'
 assert '4090' in torch.cuda.get_device_name(0)
 if arm=='A0':
  from device_graph import Decoder,DeviceLoop,model_env
  env=model_env(E.parent,REF,CFG['frozen_training_seed'],incremental=True)
  dec=Decoder(env);dec.base_seed=CFG['frozen_training_seed']
  with torch.inference_mode():model=DeviceLoop(dec,6)
  weights=env[-1]
 else:
  name='A3' if arm=='A3m' else arm
  ck=M/f'{name}-{seed}.pt';meta=read(R/f'train-{name}-{seed}.json')
  assert sha(ck.read_bytes())==meta['sha'];weights={ck.name:meta['sha']}
  data=torch.load(ck,map_location='cpu',weights_only=True)
  assert data['config_sha']==sha((C/'protocol.json').read_bytes()) and data['arm']==name and data['seed']==seed
  model=GraphFlow(name);model.load_state_dict(data['model']);model.eval().cuda()
 torch.cuda.synchronize();save(out/'model_ready.json',dict(ready=perf_counter()))
 return model,weights
def replay(s):
 words=s.split()
 if not 0<len(words)<=414:return False
 state=Prefix(grammar)
 for i,w in enumerate([*words,'<']):
  if ST.get(w,-1) not in mask.allowed_ids(state,415-i):return False
  state.append(w)
 return state.phase=='ended'
def check_raw(s):
 w=s.split();k=next((i for i,x in enumerate(w) if x.isdecimal()),len(w)); n=sum(t in EL for t in w[:k])
 if not n or not k<len(w) or (len(w)-k)%3:return False
 seen=set();nodes=set()
 for j in range(k,len(w),3):
  a,b,t=w[j:j+3]
  if not a.isdecimal() or not b.isdecimal() or t not in LABELS:return False
  u,v=int(a),int(b);key=norm(u,v,LABELS.index(t))
  if key in seen or (u==v and t=='ooo'):return False
  nodes.update((u,v));seen.add(key)
 return nodes==set(range(n))
def assess(rows,v):
 valid=v.check([z['slices'] for z in rows])
 for r,fl in zip(rows,valid,strict=True):
  r['raw_valid']=check_raw(r['slices'])
  r['c2']=replay(r['slices']) and r['status']=='EOS'
  r['native_bool']=bool(fl)
  r['native_parse']=bool(r['c2'] and fl)
 return rows
def finalize(j,stats,rows,v,out):
 start=perf_counter();assess(rows,v)
 stats.update(native_check_started=start,native_check_finished=perf_counter(),n_c2=sum(x['c2'] for x in rows))
 req=publish(rows,stats,out,j,'s0n6g1')
 for k,r in enumerate(req):r['reconstruction_seed']=stats['seed']+k
 save(out/f'pool_{j:03d}.json',dict(metrics=stats,requests=req))
 return stats
def rollout(model,arm,target,seed,steps,train):
 # Generation has no target coordinates, topology, actual crystal system or gap.
 w=target['raw'].split();assert w[-1]=='0' and not any(x.isdecimal() for x in w[:-1])
 atoms=[x for x in w[:-1] if x in EL];head=w[:len(w)-1-len(atoms)]
 assert head+atoms+['0']==w
 if arm=='A0':
  stats,items=model.run(target,seed,'bucket8')
  stats.update(batch_forward=stats['launches']*8+len(w)+2,lanes=6)
  return stats,items
 t=perf_counter()
 node=torch.tensor([[ST[x] for x in atoms]]*6,device='cuda')
 en=torch.full((6,),target['property'],device='cuda');phase=phases(torch.full((6,),PHASES.index(target['phase']),device='cuda'))
 y=model.generate(node,en,phase,steps,seed,arm=='A3m')
 codes=(y.long()*(1<<torch.arange(27,device='cuda'))).sum(-1).cpu().tolist()
 rows=[]
 for i,group in enumerate(codes):
  text=decode(head,atoms,group);nt=len(text.split())
  rows.append(dict(draw=i,seed=train,request_id=f"{target['structure_group']}-{i}",target_id=target['structure_group'],
   target_composition=target['composition'],condition={'formation_energy_per_atom':target['property']},reconstruction_seed=seed+i,
   sampling_seed=seed,tape_sha=sha(f"torch_cuda:{seed}:lane:{i}:steps:{steps}"),status='EOS' if nt<=414 else 'LENGTH_LIMIT',
   slices=text,forward=steps,tokens=nt,native_parse=False))
 end=perf_counter()
 return dict(target=target['structure_group'],seed=seed,mode=arm,wall_s=end-t,start=t,end=end,capture_s=0.,native_and_result_readback_s=0.,
  launches=steps,chunk=1,short_blocks=0,requests=6,batch_forward=steps,lanes=12 if arm=='A1g' else 6),rows
def diagnostic(model,arm,seed,out,v):
 import ast
 from itertools import islice
 src=list(islice((x for x in rows(D/'clean.csv') if x['split']=='validation'),24))
 order=read(C/'order.json');meta=read(C/'headers.json')
 for i,x in enumerate(src):
  comp=dict(ast.literal_eval(x['formula']));z=int(x['nodes'])//sum(comp.values())
  atoms=sorted([t for t,n in comp.items() for _ in range(z*n)],key=lambda t:(order[t],t))
  h,ph=meta.get(str(sorted(Counter(atoms).values())),meta.get(str(len(atoms)),meta['fallback']))
  target=dict(structure_group=x['group'],raw=' '.join([h,*atoms,'0']),property=float(x['energy']),phase=ph,composition=' '.join(sorted(comp)))
  for steps in CFG['steps_diagnostic']:
   stats,items=rollout(model,arm,target,14775000+seed+i,steps,seed)
   assess(items,v)
   save(out/f'val-{i}-{steps}.json',dict(stats=stats,items=items))
def main():
 global E,REF
 arm,sd,roster,dest,tape=sys.argv[1:]
 sd=int(sd);dest=Path(dest);dest.mkdir(parents=True,exist_ok=False)
 v=Validator(exps.parent,base.parents[3]/'slices-inverse-generation',dest)
 try:
  import flow14
  globals().update({k:v for k,v in vars(flow14).items() if not k.startswith('_')})
  sys.path.insert(0,str(next(P.glob('P30_*/src'))))
  install(E.parent,REF,E/'innovation2-wave8/config/c2-snapshot.json',lambda _:False)
  model,weights=setup(arm,sd,dest,v)
  if roster=='validation':
   diagnostic(model,arm,sd,dest,v)
   save(dest/'done.json',dict(arm=arm,weights=weights));return
  cfg=read(Path(roster))
  with ThreadPoolExecutor(max_workers=1) as worker:
   tasks=[]
   for i,t in enumerate(cfg):
    target={k:t[k] for k in ['raw','property','phase','structure_group','composition']}
    stats,items=rollout(model,arm,target,int(tape)+i,CFG['main_steps'],sd)
    tasks.append(worker.submit(finalize,i,stats,items,v,dest))
   measured=[job.result() for job in tasks]
  save(dest/'results.json',dict(measurements=measured,weights=weights,device=torch.cuda.get_device_name(),peak=torch.cuda.max_memory_allocated(),arm=arm))
 finally:v.close()
if __name__=='__main__':main()
