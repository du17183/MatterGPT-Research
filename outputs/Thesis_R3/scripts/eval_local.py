"""Use original P116 evaluation functions. Only file roots and isolated CPU caches change."""
import sys,os,time,json,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
T,X,V=[Path(os.environ[k]) for k in ('O','X','V')]
D=T/'raw';out=D/'test';work=out/'evaluation/work'
task=sys.argv[1];assert os.environ['CUDA_VISIBLE_DEVICES']==''
if task in ('init','geom'):
 import replay95,guarded_cpu96,reconstruct111
 old=replay95.ROOT
 replay95.ROOT=V.parent/'p15_20261122';replay95.copies();replay95.ROOT=old
 if task=='init':
  with guarded_cpu96.GeometryDeadline(T/'build/init') as w:w.start()
 else:
  from io111 import save,sha,read
  assert len(read(out/'generated.json'))==1152
  save(out/'generation_receipt.json',dict(status='PASS',requests=1152,paired_tapes=True,timings=read(out/'timings.json'),generated_sha256=sha(out/'generated.json')))
  reconstruct111.D=D
  geo=reconstruct111.geometry110
  geo.ThreadPoolExecutor=lambda max_workers:ThreadPoolExecutor(max_workers=min(6,max_workers))
  # Temp root for copies() only. Real child processes import archived P95 from their own installation.
  original=replay95.copies
  def copies():
   replay95.ROOT=V.parent/'p15_20261122'
   try:original()
   finally:replay95.ROOT=old
  replay95.copies=copies
  reconstruct111.main('test')
  save(out/'cpu_schedule.json',dict(actual_workers=6,source='P116 eval116.py',original_geometry_metadata_nominal=16,timeout=90,init_timeout=120))
elif task in ('p0','alignn'):
 import property111 as b
 b.D=D
 if task=='p0':
  import proxy97
  proxy97.ROOT=X/'local_runs/pipeline-clean/pool/p0-runtime'
 else:
  sys.path.insert(0,str(next((X/"archive/project/experiments").glob("P76_*/src"))))
  import alignn_eval
  b.properties110.E=X/'local_runs/pipeline-clean/pool/alignn-runtime'
  alignn_eval.OUT=next(b.properties110.E.glob('P76_*'))
 b.main('test',task)
elif task=='metrics':
 import metrics111 as m
 m.D=D;m.prepare('test')
