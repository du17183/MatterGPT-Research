"""Scoped importer, disabled outside the evaluation stage's startup."""
from pathlib import Path
import builtins,json,sys,importlib,types,hashlib
B=Path(__file__).resolve().parents[1];E=B.parent
def apply(stage,mode):
 old=builtins.__import__;ev=[]
 if mode in ('fixed','six','prior'):return ev,old
 if mode=='manual':
  sys.path.insert(0,str(E/'innovation2-batch04/I11'))
  import algorithm
  if stage=='geom':assert algorithm.choose()['enable']
  return algorithm.defer()
 test=mode.startswith('test')
 path=B/'config'/('menu.json' if test else 'policy.json')
 a=json.loads(path.read_bytes())[stage][mode[4:].split('-')[0] if test else mode]
 sites={};caps=set()
 for r in a:
  if r['op']=='cap':caps.update(r['consumers']);continue
  if hashlib.sha256(Path(r['source']).read_bytes()).hexdigest()!=r['sha256']:raise RuntimeError('version mismatch')
  sites[r['caller'],r['module'],tuple(r['fields'])]=r['op']
 if not sites and not caps:return ev,old
 def resolve(mod,sym):
  ev.append(('force',mod,sym))
  return getattr(importlib.import_module(mod),sym)
 class Plot:
  def __getattr__(self,name):return resolve('matplotlib.pyplot',name)
 def bind(m,k):return lambda *x,**y:resolve(m,k)(*x,**y)
 def hook(name,globals=None,locals=None,fromlist=(),level=0):
  caller=(globals or {}).get('__name__','')
  if not level:
   if caller in caps and name=='torchmetrics.utilities.imports' and '_MATPLOTLIB_AVAILABLE' in (fromlist or ()):
    lib=old(name,globals,locals,fromlist,level);ev.append(('cap',caller))
    return types.SimpleNamespace(**{k:False if k=='_MATPLOTLIB_AVAILABLE' else getattr(lib,k) for k in fromlist})
   kind=sites.get((caller,name,tuple(fromlist or ())))
   if kind:
    ev.append((kind,caller,name))
    if kind=='plot':return types.SimpleNamespace(pyplot=Plot())
    return types.SimpleNamespace(**{k:bind(name,k) for k in fromlist})
  return old(name,globals,locals,fromlist,level)
 builtins.__import__=hook
 return ev,old
