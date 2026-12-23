#!/usr/bin/env bash
set -euo pipefail
w=$(cd "$(dirname "$0")/.." && pwd)
tag=${1:-live}
exec 9>"/tmp/mattergpt-w41-gpu.lock"
flock -n 9
schedule=$(python3 - "$w" <<'PY'
import json
from pathlib import Path
import sys
root=Path(sys.argv[1])
gate=json.loads((root/"raw/w41e-evaluation.json").read_bytes())
if gate["gate"]!="PASS":
    raise SystemExit("W41-E is not PASS")
for group,rec in json.loads((root/"config/live-seal.json").read_bytes())["rosters"].items():
    for i,iteration in enumerate(rec["seeds"]):
        for arm in rec["order"][i*5:i*5+5]:
            print(group,arm,iteration)
PY
)
if ! nvidia-smi --query-compute-apps=process_name --format=csv,noheader | awk 'NF && $0 != "/opt/uuyc/bin/uuyc_server" {busy=1} END {exit busy}'; then
   printf 'Other GPU compute detected.\n' >&2
   exit 4
fi
trap 'nvidia-smi --query-compute-apps=pid,process_name,used_gpu_memory --format=csv,noheader > "$w/raw/gpu-after-development.log"' EXIT
while read -r group arm iteration; do
    bash "$w/src/run_live.sh" "$group" "$arm" "$iteration" "$tag"
done <<< "$schedule"
