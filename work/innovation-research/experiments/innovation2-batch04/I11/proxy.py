from pathlib import Path
import sys,json,builtins
from algorithm import defer,E
sys.path[:0]=[str(E/'innovation2-wave2/src'),str(E/'innovation2-batch03/I11')]
import resident_proxy as rp
original=rp.setup
def setup(script,stage,root,resource):
 ev,off=defer()
 try:f=original(script,stage,root,resource)
 finally:builtins.__import__=off
 if stage=='p0' and __import__('os').environ['OPERAND']=='joint':
  from energy import specialize
  f=specialize(f)
  (root/'energy-only.txt').write_text('total_energy only\n')
 (root/'deferred.json').write_text(json.dumps(dict(stage=stage,trace=ev,sklearn='sklearn' in sys.modules,plt='matplotlib.pyplot' in sys.modules)))
 return f
if __name__=='__main__':
 rp.setup=setup
 rp.main()
