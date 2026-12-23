#!/usr/bin/env bash
set -euo pipefail
w=$(cd "$(dirname "$0")/.." && pwd)
tag=${1:-live}
exec 9>"/tmp/mattergpt-w42-gpu.lock"
flock -n 9
schedule=$(python3 - "$w" <<'PY'
import json
from pathlib import Path
import sys
w=Path(sys.argv[1])
if json.loads((w/"raw/cpu-validation.json").read_bytes())["gate"]!="PASS":
    raise SystemExit("W42-D is not PASS")
for group, rec in json.loads((w/"config/live-seal.json").read_bytes())["rosters"].items():
    for i, seed in enumerate(rec["seeds"]):
        for arm in rec["order"][i*5:i*5+5]:
            print(group,arm,seed)
PY
)
nvidia-smi --query-gpu=name,driver_version,memory.free --format=csv,noheader > "$w/raw/gpu-before.log"
nvidia-smi --query-compute-apps=pid,process_name,used_gpu_memory --format=csv,noheader >> "$w/raw/gpu-before.log"
if ! nvidia-smi --query-compute-apps=process_name --format=csv,noheader | awk 'NF && $0 != "/opt/uuyc/bin/uuyc_server" {busy=1} END {exit busy}'; then
   printf 'Other GPU compute detected.\n' >&2
   exit 4
fi
trap 'nvidia-smi --query-compute-apps=pid,process_name,used_gpu_memory --format=csv,noheader > "$w/raw/gpu-after.log"' EXIT
while read -r group arm seed; do
  bash "$w/src/run_live.sh" "$group" "$arm" "$seed" "$tag"
done <<< "$schedule"
