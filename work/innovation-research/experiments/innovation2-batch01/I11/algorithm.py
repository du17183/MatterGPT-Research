from core import *
def shorten(src):
 # dependency cut AFTER the final K,V projections, before unused output
 a='            if indices is None:'
 b='            if not use_packed:'
 assert src.count(a)==1 and src.count(b)==1
 return src.replace(b,'''            if p is self.layers[-1] and depth < self.want:
                return None
'''+b)
def install(loop):
 import inspect
 cls=type(loop.kv);scope=vars(sys.modules[cls.__module__]).copy()
 import textwrap
 exec(textwrap.dedent(shorten(inspect.getsource(cls.forward))),scope)
 loop.kv.forward=scope['forward'].__get__(loop.kv)
 run=loop.run
 def patched(target,seed,mode):
  loop.kv.want=len(loop.d.setup(target,loop.size)[0])
  return run(target,seed,mode)
 loop.run=patched
def unit(dev):
 import inspect,sys
 sys.path.insert(0,str(E/'innovation2-wave3/src'))
 from paired_decode import Packed
 src=shorten(inspect.getsource(Packed.forward))
 assert src.index('return None')>src.index('copy_(v)') and src.index('return None')<src.index('if not use_packed')
 return dict(cut_after_cache=True)
