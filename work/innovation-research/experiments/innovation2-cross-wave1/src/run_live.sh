#!/usr/bin/env bash
set -euo pipefail
exp=$(cd -- "$(dirname -- "$0")/.." && pwd)
experiments=$(dirname -- "$exp")
repo=$(dirname -- "$experiments")
workspace=$(cd -- "$repo/../.." && pwd)
ref="$workspace/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
block="$1"
arm="$2"
run_kind="${3:-live}"
out="$exp/raw/$run_kind-$block-$arm"
if [[ -e "$out/runtime.json" ]]; then
  exit 0
fi
read -r weights seed < <(python -B - "$exp/config/live-seal.json" "$block" <<'PY'
import json
import sys
with open(sys.argv[1]) as handle:
    record=json.load(handle)['rosters'][sys.argv[2]]
print(record['checkpoint'],record['seed'])
PY
)
batch=6
parameters=()
case "$arm" in
  fixed) decoder="$experiments/innovation2-wave8/src/split_device.py"; batch=3 ;;
  six) decoder="$experiments/innovation2-routing-ablation/src/pool_decode.py"; parameters=(s0n6g1) ;;
  edit) decoder="$exp/src/live.py"; if [[ "$run_kind" == livefast ]]; then parameters=(--bounded-edit); fi ;;
  *) exit 2 ;;
esac
echo "$block $arm starts"
taskset -c 0,2,4,6,8,10,12,14,16 python -B "$experiments/innovation2-wave7/src/shared_geometry.py" \
  "$experiments/GPU_RECON_4090" "$ref" fenced "$out-generate" "$out" \
  --roster "$exp/config/roster-$block.json" --pools 8 --workers 6 --arm b3 --generate \
  taskset -c 16 env -u CUDA_VISIBLE_DEVICES -u NVIDIA_VISIBLE_DEVICES "$ref/.venv-gpu/bin/python" \
  -Bu "$decoder" "${parameters[@]}" "$repo" "$ref" "$exp/config/roster-$block.json" "$out-generate" \
  --mode bucket8 --publish-directly --batch "$batch" --targets 8 --base-seed "$weights" --seed "$seed" > "$out.log" 2>&1
echo "$block $arm complete"
