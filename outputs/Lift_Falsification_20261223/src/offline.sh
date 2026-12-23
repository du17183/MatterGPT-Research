#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PY="${PY:-python3}"
"$PY" src/consistency.py
"$PY" - <<'PY'
import tempfile,pathlib,sys,subprocess
import pandas as pd
with tempfile.TemporaryDirectory() as tmp:
 for script in ['analyse','diagnostics']:
  subprocess.run([sys.executable,'src/'+script+'.py',tmp],check=True,stdout=subprocess.DEVNULL)
 files=sorted(pathlib.Path(tmp).glob('*.csv'))
 for f in files:
  orig=pathlib.Path('results')/f.name
  if f.read_bytes()!=orig.read_bytes():
   pd.testing.assert_frame_equal(pd.read_csv(f),pd.read_csv(orig),rtol=1e-10,atol=1e-10)
  print('OK',f.name)
 assert len(files)==11
PY
if [ "${1:-stats}" = native ];then "$PY" src/check.py panel;fi

