from pathlib import Path
import json,sys,os,time,inspect
B=Path(__file__).resolve().parents[1];E=B.parent;ref=B.parents[3]/'slices-inverse-generation'
def specialize(fn,method,trace):
 import torch,proxy97
 c=inspect.getclosurevars(proxy97.predict).nonlocals['calculator']
 old=c.call_model;graph=c.model
 from nequip.integrations.ase import NequIPCalculator
 assert type(c)==NequIPCalculator
 path=next(ref.glob('recovery_assets/restored/experiments/P407_*/runtime/nequip/NequIP-OAM-L-*.pth'))
 import hashlib
 assert hashlib.sha256(path.read_bytes()).hexdigest()==proxy97.identity
 graph=torch.jit.load(str(path),map_location='cpu').eval()
 assert 'grad(' in graph.model.code
 core=graph.model.func.eval()
 tick=time.perf_counter()
 if method=='optimize_for_inference':core=torch.jit.optimize_for_inference(core)
 elif method=='freeze':core=torch.jit.freeze(core)
 else:raise ValueError(method)
 trace.update(compile_s=time.perf_counter()-tick,engine=method,model_sha=proxy97.identity)
 keys=set(graph.model_input_fields)
 def call(data):
  if 'pos' not in data or 'cell' not in data or 'edge_vectors' in data or ('batch' in data and int(data['batch'].max())>0):return old(data)
  data={k:v for k,v in data.items() if k in keys}
  data['cell']=data['cell'].view(-1,3,3)
  with torch.no_grad():
   out=core(data)
   return {'total_energy':out['total_energy']}
 c.call_model=call
 return fn
