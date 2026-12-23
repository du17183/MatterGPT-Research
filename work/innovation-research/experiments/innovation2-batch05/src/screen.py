from core import *
from fit import names
import gc,hashlib
sys.path[:0]=[str(E/f'innovation2-wave{n}/src') for n in (5,8)]+[str(E/'innovation2-routing-ablation/src')]
from split_device import Validator
from pool_selection import publish
from grammar_snapshot import install
def main():
 torch.set_num_threads(1);torch.backends.cuda.matmul.fp32_precision='ieee'
 assert '4090' in torch.cuda.get_device_name()
 install(R,REF,S,lambda _:False)
 from device_graph import DeviceLoop,Decoder,model_env
 k=int(sys.argv[1]);out=B/('raw/screen' if k==0 else 'raw/screen2');out.mkdir(exist_ok=True)
 v=Validator(R,REF,out)
 seed=read(B/'config/live-seal.json')['rosters']['dev-a']['seeds'][k]
 roster=read(B/'config/roster-dev-a.json')
 env=model_env(R,REF,9301,incremental=True)
 m=env[0];old=m.head
 try:
  for name in ['six','mle']+[n for n in names if n not in names[14:17]]:
   path=out/name;path.mkdir(exist_ok=True)
   if (path/'results.json').exists():continue
   m.head=old;gc.collect();torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats()
   if name not in ('six','I11','I12'):
    head=get(name,old.weight.cpu())
    head.load_state_dict(torch.load(B/'raw'/f'{name}.pt',weights_only=True,map_location='cpu'))
    m.head=head.eval().requires_grad_(False).cuda()
   dec=Decoder(env);dec.base_seed=9301
   with torch.inference_mode():
    l=DeviceLoop(dec,6)
    if name in ('I11','I12'):loadmod(name).install(l)
    allstats=[]
    for i,row in enumerate(roster):
     st,rr=l.run(row,seed+i,'bucket8')
     if name in ('six','I11','I12'):
      h=hashlib.sha256()
      # Compare all layer caches over the entire prefix computed for this batch, ignoring uninitialized tails.
      depth=min(l.kv.depth,int(l.count)+1)
      for c in l.kv.cache:h.update(c[...,:depth,:].cpu().numpy().tobytes())
      st['kv']=h.hexdigest()
     eos=[a for a in rr if a['status']=='EOS']
     for a,ok in zip(eos,v.check([a['slices'] for a in eos]),strict=True):a['native_parse']=ok
     pub=publish(rr,st,path,i,'s0n6g1',None)
     st.update(tokens=sum(a['forward'] for a in rr),steps=st['launches']*8+len(dec.setup(row,6)[0])+1)
     save(path/f'pool_{i:03d}.json',dict(metrics=st,requests=pub))
     allstats.append(st)
    save(path/'results.json',dict(**metrics('cuda'),measurements=allstats))
    print(name,[sum(r['proposal_counts'][k] for r in allstats) for k in ['native_valid','topology_eligible']],flush=True)
    del l,dec
 finally:v.close()
if __name__=='__main__':main()
