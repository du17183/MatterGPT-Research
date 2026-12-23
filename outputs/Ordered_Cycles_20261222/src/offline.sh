#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
"${PY:-python3}" - <<'PY'
import sys,os,tempfile,subprocess
from pathlib import Path
import pandas as pd
root=Path.cwd()
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp)
 for name in ['src','config','data','raw']:(t/name).symlink_to(root/name)
 (t/'results').mkdir()
 for s in ['stats','extra','quota_stats','verify']:
  subprocess.run([sys.executable,'src/'+s+'.py'],check=True,cwd=t,stdout=subprocess.DEVNULL if s!='verify' else None)
 n=0
 for f in sorted((t/'results').glob('*.csv')):
  src=root/'results'/f.name
  if f.read_bytes()!=src.read_bytes():
   pd.testing.assert_frame_equal(pd.read_csv(f),pd.read_csv(src),atol=1e-11,rtol=1e-11)
  print('OK',f.name);n+=1
 assert n==11,n
PY

