from pathlib import Path
import sys,json,builtins,os,time
from switches import bits,loader
from importer import apply,E
sys.path[:0]=[str(E/'innovation2-wave2/src'),str(E/'innovation2-batch03/I11')]
import resident_proxy as rp
original=rp.setup
def setup(script,stage,root,resource):
 mode=os.environ['RESCUE_ARM'];t=time.perf_counter()
 ev,off=apply(stage,loader(mode))
 try:f=original(script,stage,root,resource)
 finally:builtins.__import__=off
 if stage=='p0' and bits(mode)[1]:
  if mode=='auto':from energy import specialize
  else:from general import specialize
  f=specialize(f)
  (root/'energy-only.txt').write_text('total_energy only\n')
 (root/'deferred.json').write_text(json.dumps(dict(stage=stage,mode=mode,trace=ev,sklearn='sklearn' in sys.modules,plt='matplotlib.pyplot' in sys.modules,elapsed=time.perf_counter()-t)))
 return f
if __name__=='__main__':
 rp.setup=setup
 rp.main()
