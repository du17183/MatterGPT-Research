#!/usr/bin/env bash
set -euo pipefail
exp=$(cd -- "$(dirname -- "$0")/.." && pwd)
experiments=$(dirname -- "$exp")
workspace=$(cd -- "$experiments/../../.." && pwd)
ref="$workspace/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
phase="$1"
case "$phase" in
  baseline|typed|voltage|untyped|joint_voltage) ;;
  *) exit 2 ;;
esac
run="$exp/raw/endpoint-$phase"
if [[ -e "$run/runtime.json" ]]; then
  exit 0
fi
input=$(mktemp -d)
trap 'rm -rf -- "$input"' EXIT
count=$(python -B - "$exp/raw" "$phase" "$input" <<'PY'
import json
from pathlib import Path
import sys

raw, arm, staging = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
plan = 'joint-plan.json' if arm == 'joint_voltage' else 'edit-plan.json'
rows = json.loads((raw/plan).read_bytes())
count = 0
for index, row in enumerate(rows):
    if arm == 'joint_voltage':
        enabled = bool(row['joint']['submitted_edits'])
    elif arm == 'baseline':
        enabled = any(row['passed'][p]['submitted_edit'] for p in ('typed','voltage','untyped'))
    else:
        enabled = row['passed'][arm]['submitted_edit']
    if enabled:
        name = f'pool_{index:03d}.json'
        (staging/name).symlink_to(raw/f'input-{arm}'/name)
        count += 1
print(count)
PY
)
printf '%s %s starts\n' "$phase" "$count"
taskset -c "${MATTERGPT_ENDPOINT_AFFINITY:-0,2,4,6,8,10,12,14,16}" python -B "$experiments/GPU_RECON_4090/source/pipeline.py" \
  "$input" "$run" \
  --roster "$exp/raw/roster.json" --pools "$count" --workers 6 --arm b3 > "$run.log" 2>&1
printf '%s complete\n' "$phase"
