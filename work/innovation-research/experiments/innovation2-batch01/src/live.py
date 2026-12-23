"""Patch only the local launcher's call sites. Preserve the historical validation + publication order."""
from pathlib import Path
import sys,ast
B=Path(__file__).resolve().parents[1]; E=B.parent
s=E/'innovation2-wave8/src/split_device.py'
sys.path[:0]=[str(s.parent),str(E/'innovation2-routing-ablation/src')]
from pool_selection import publish
arm=sys.argv.pop(1)
def inject(loop):
 import torch
 from core import get,loadmod
 if arm in ('I11','I12'):loadmod(arm).install(loop)
 elif arm!='six':
  head=get(arm,loop.model.head.weight.detach().cpu())
  head.load_state_dict(torch.load(B/'raw'/f'{arm}.pt',map_location='cpu',weights_only=True))
  loop.model.head=head.cuda().eval().requires_grad_(False)
 return loop
tree=ast.parse(s.read_bytes())
main,=[v for v in tree.body if getattr(v,'name',None)=='main']
body,=[v for v in main.body if isinstance(v,ast.Try)]
device,=[v for v in ast.walk(body) if isinstance(v,ast.Assign) and ast.unparse(v.targets[0])=='device']
device.value=ast.Call(ast.Name('_inject',ast.Load()),[device.value],[])
final,=[v for v in body.body if getattr(v,'name',None)=='finalize']
k,=[i for i,v in enumerate(final.body) if isinstance(v,ast.Assign) and ast.unparse(v.targets[0])=='dest']
final.body[k:k]=ast.parse('rows=_publish(rows,stats,args.out,j,"s0n6g1",None)').body
withpool,=[v for v in body.body if isinstance(v,ast.With) and 'ThreadPoolExecutor' in ast.unparse(v)]
body.body.insert(body.body.index(withpool)+1,ast.parse('completed[-1]["peak_allocated_bytes"]=torch.cuda.max_memory_allocated()').body[0])
exec(compile(ast.fix_missing_locations(tree),str(s),'exec'),{'__file__':str(s),'__name__':'__main__','_inject':inject,'_publish':publish})
