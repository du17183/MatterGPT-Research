"""Stop only our orphaned geometry lane after timeout, only after verifying parent/session and absolute output identity."""
from pathlib import Path
import signal,os,time,json
root=Path(__file__).resolve().parents[1]
out=root/'raw/live-formal-a-0-six'
receipt=json.loads((out/'resident_workers/shared/ready.json').read_bytes())
assert receipt['workers']['2']==374778
for i in range(100):
 if (out/'runtime.json').exists():print('completed');break
 log=(root/'logs/series.log').read_text()
 if 'exit status 124' in log:
  for pid in receipt['workers'].values():
   p=Path('/proc')/str(pid)
   if not (p/'cmdline').exists():continue
   args=(p/'cmdline').read_bytes()
   if not args:continue
   assert str(out/'resident_workers/shared/ready.json').encode() in args and b'shared_geometry.py' in args
   print('expired worker',pid,flush=True)
   try:os.kill(pid,signal.SIGTERM)
   except ProcessLookupError:pass
  break
 time.sleep(1)
