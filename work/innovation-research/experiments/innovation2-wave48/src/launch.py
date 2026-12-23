"""Paired process bootstrap. Install the same exact neighborhood adapter on all arms."""
import sys,os,inspect,textwrap,json,builtins,importlib.util,time
from pathlib import Path
from switches import CELLS,bits,loader
from importer import B,E,apply
sys.path.insert(0,str(E/'innovation2-wave7/src'))
import shared_geometry as sh,staged_bootstrap as sb
def ancestor():
 spec=importlib.util.spec_from_file_location('ancestor',E/'innovation2-batch02/I11/algorithm.py')
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 if os.environ['RESCUE_ARM'] in ('plain','jit'):mod.plan=lambda path:dict(shared=True,static=True)
 return mod.launch()
def main():
 if sys.argv[1]=='broker':
  mode=sys.argv.pop(2);prime=sh.prime_geometry
  def bridge(home,*args):
   t=time.perf_counter()
   ev,off=apply('geom',loader(mode))
   try:result=prime(home,*args)
   finally:builtins.__import__=off
   from neighbor_guard import install
   install(args[-1].geometry.original,home)
   audit=dict(mode=mode,guard=True,trace=ev,plt='matplotlib.pyplot' in sys.modules,elapsed=time.perf_counter()-t)
   (home/'deferred.json').write_text(json.dumps(audit))
   return result
  sh.prime_geometry=bridge
  if bits(mode)[0]:return ancestor()
  _,_,a,r,cores,w,*fixed=sys.argv
  return sh.broker(Path(a),Path(r),cores.split(','),Path(w),fixed)
 mode=sys.argv.pop(1);os.environ['RESCUE_ARM']=mode
 target=Path(__file__).resolve()
 original=sh.subprocess.Popen
 def broker(args,*rest,**k):
  if isinstance(args,list) and 'broker' in args and str(args[0])=='taskset':
   j=args.index('broker');args=[*args[:j-1],str(target),'broker',mode,*args[j+1:]]
  return original(args,*rest,**k)
 sh.subprocess.Popen=broker

 assert mode=='fixed' or mode=='ordinary' or mode in CELLS
 code=textwrap.dedent(inspect.getsource(sb.ScheduledProxy.launch))
 needle='stage=Path(proxy_stream.__file__).with_name("resident_proxy.py")'
 assert code.count(needle)==1
 scope=dict(vars(sb),special=target.with_name('proxy.py'))
 exec(code.replace(needle,'stage=special'),scope)
 sb.ScheduledProxy.launch=scope['launch']
 return ancestor() if bits(mode)[0] else sh.pipeline(bootstrap_class=sh.SharedBootstrap)
if __name__=='__main__':raise SystemExit(main())
