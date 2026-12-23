#!/usr/bin/env bash
# Run from the package or any folder. Do all work in a new temporary directory.
set -euo pipefail
base=$(cd "$(dirname "$0")/.." && pwd)
export CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
tmp=$(mktemp -d)
echo "Replay in $tmp"
cd "$base"
if test -f Batch16_SHA256SUMS; then sha256sum --quiet -c Batch16_SHA256SUMS; fi
mkdir -p "$tmp/logs" "$tmp/results"
cp -R src config raw Batch16_Algorithm_Comparison.md "$tmp/"
cp logs/precheck.sha256 "$tmp/logs/"
cd "$tmp"
for name in audit run stats sensitivity; do
  python -Bu "src/$name.py" >"logs/$name.log"
done
python -B src/validate.py >logs/validate.json
python -B src/tables.py
python -B - "$base" <<'PY'
import sys,csv,json
from pathlib import Path
root=Path(sys.argv[1])
files=list(Path('results').glob('*'))
assert set(x.name for x in files)==set(x.name for x in (root/'results').glob('*'))
for f in files:
 if f.suffix!='.csv':
  assert json.loads(f.read_bytes())==json.loads((root/f).read_bytes()),f
  continue
 def rows(path):
  with path.open() as q:
   for x in csv.DictReader(q):
    yield {k:v for k,v in x.items() if k not in ['us','raw_us','us_p50','us_p95']}
 for a,b in zip(rows(f),rows(root/f),strict=True):assert a==b,(f,a,b)
assert json.load(open('logs/validate.json'))==json.load(open(root/'logs/validate.json'))
print('PASS: all',len(files),'result files reproduce excluding variable latency fields')
PY
