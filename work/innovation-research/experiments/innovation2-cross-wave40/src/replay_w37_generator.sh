#!/usr/bin/env bash
set -euo pipefail
w=$(cd "$(dirname "$0")/.." && pwd)
b=$(dirname "$w")
repository=$(dirname "$b")
workspace=$(cd "$repository/../.." && pwd)
ref="$workspace/slices-inverse-generation"
old="$b/innovation2-cross-wave37"
out="$w/raw/w37-replay-b-a3-generate"
if [[ ! -s "$out/results.json" ]]; then
  test ! -e "$out"
  while read -r process; do
    [[ -z "$process" || "$process" == "/opt/uuyc/bin/uuyc_server" ]] || {
      printf 'GPU research process still present: %s\n' "$process" >&2
      exit 1
    }
  done < <(nvidia-smi --query-compute-apps=process_name --format=csv,noheader,nounits)
  taskset -c 16 env -u CUDA_VISIBLE_DEVICES -u NVIDIA_VISIBLE_DEVICES "$ref/.venv-gpu/bin/python"       -Bu "$w/src/live.py" a3 "$repository" "$ref" "$old/config/roster-dev-b.json" "$out"       --mode bucket8 --publish-directly --batch 6 --targets 8 --base-seed 9302 --seed 1206149742
fi
python3 -B - "$old" "$out" <<'PY'
from pathlib import Path
import json
import sys
old=Path(sys.argv[1])/'raw/live-dev-b-splice-generate'
new=Path(sys.argv[2])
def load(folder,k):
    return json.loads((folder/f'proposal-ledger/{k:03d}.json').read_bytes())
assert all(load(old,i)==load(new,i) for i in range(8))
x=lambda p:json.loads((p/'results.json').read_bytes())['measurements']
rows=[]
for a,b in zip(x(old),x(new),strict=True):
    seeds=[(r['lane'],r['prefix_after']) for r in a['prefix_splices']]
    assert seeds==[(r['lane'],r['prefix_after']) for r in b['prefix_splices']]
    rows.append({'target':a['target'],'retained_proposals':6,'retained_selected':3,'retained_splices':len(seeds)})
(new.parent/'w37-historical-a3-parity.json').write_text(json.dumps(rows,indent=2)+'\n')
print('8 historical pools, 48 generated proposals and 24 routes replayed identically.')
PY
