"""Output-demand slicing. Reuse the prior heterogeneous ancestor as an explicit factorial control."""
from pathlib import Path
import sys,inspect,textwrap,json,os,importlib.util
B=Path(__file__).resolve().parents[1];E=B.parent
def unit(dev):
 x=json.loads((B/'raw/energy-audit.json').read_text())
 assert len(x)==93 and all(t['same'] for t in x)
 return dict(exact=len(x),within_frozen_P0=True)
def install(loop):
 old=loop.run
 def demand(*args):
  t,rows=old(*args);t['required_outputs']=['P0','eform','gap','D4'];return t,rows
 loop.run=demand
def main():
 mode=sys.argv.pop(1);assert mode in ('joint','energy','ancestor')
 sys.path.insert(0,str(E/'innovation2-wave7/src'))
 import staged_bootstrap as sb,shared_geometry as sg
 if mode!='ancestor':
  f=sb.ScheduledProxy.launch
  s=textwrap.dedent(inspect.getsource(f))
  needle='stage=Path(proxy_stream.__file__).with_name("resident_proxy.py")'
  assert s.count(needle)==1
  scope=vars(sb).copy();scope['special']=Path(__file__).with_name('proxy.py')
  exec(s.replace(needle,needle+'\n    if self.kind=="p0":stage=special'),scope)
  sb.ScheduledProxy.launch=scope['launch']
 if mode=='energy':
  return sg.pipeline(bootstrap_class=sg.SharedBootstrap)
 path=E/'innovation2-batch02/I11/algorithm.py'
 spec=importlib.util.spec_from_file_location('audit_shared',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 return m.launch()
if __name__=='__main__':raise SystemExit(main())
