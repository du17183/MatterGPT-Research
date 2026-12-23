#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
"${PY:-python3}" - <<'PYCODE'
import tempfile,sys,os,subprocess,contextlib,io
from pathlib import Path
import pandas as pd
import numpy as np
root=Path.cwd()
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp)
 (t/'config').symlink_to(root/'config')
 (t/'raw').mkdir()
 (t/'results').mkdir()
 for f in (root/'raw').iterdir():
  if f.name!='full.csv':(t/'raw'/f.name).symlink_to(f)
 os.chdir(t)
 for name in ('stats','report_data'):
  subprocess.run([sys.executable,str(root/'src'/(name+'.py'))],check=True,stdout=subprocess.DEVNULL)
 def part(name,left,right,insert):
  s=(root/'src'/name).read_text()
  code=s[:s.index(left)]+insert+'\n'+s[s.index(right):]
  with contextlib.redirect_stdout(io.StringIO()):exec(compile(code,name,'exec'),{})
 part('repeat.py','lib=ct.CDLL','v=pd.read_csv','')
 part('attribution.py','prev=pd.read_csv','def summarize',"hist=pd.read_csv('raw/history.csv')")
 paths=[Path('raw/full.csv'),*sorted(Path('results').glob('*.csv'))]
 for f in paths:
  if f.read_bytes()!=(root/f).read_bytes():
   pd.testing.assert_frame_equal(pd.read_csv(f),pd.read_csv(root/f),rtol=1e-12,atol=1e-12)
  print('OK',f)
 assert len(paths)>=17
 print('RECOMPUTED',len(paths))
 os.chdir(root)
PYCODE
