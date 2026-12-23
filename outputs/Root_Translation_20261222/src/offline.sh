#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export G="${G:-$PWD}" PYTHONDONTWRITEBYTECODE=1
"${PY:-python3}" - "${1:-stats}" <<'PY'
import subprocess,tempfile,sys
from pathlib import Path
import pandas as pd
with tempfile.TemporaryDirectory() as td:
 p=Path(td)
 scripts=['stats']
 if sys.argv[1]=='native':scripts.append('evidence')
 for name in scripts:
  subprocess.run([sys.executable,'src/'+name+'.py',td],check=True,stdout=subprocess.DEVNULL)
 for dest in sorted(p.glob('*')):
  ref=Path('results')/dest.name
  if dest.read_bytes()!=ref.read_bytes():
   if dest.suffix!='.csv':raise RuntimeError(str(dest))
   pd.testing.assert_frame_equal(pd.read_csv(dest),pd.read_csv(ref),atol=1e-11,rtol=1e-11)
  print('OK',dest.name)
 print('recomputed',len(list(p.glob('*'))))
PY

