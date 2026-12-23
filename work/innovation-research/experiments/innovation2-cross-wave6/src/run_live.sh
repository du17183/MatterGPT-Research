#!/usr/bin/env bash
set -euo pipefail
exp=$(cd -- "$(dirname -- "$0")/.." && pwd)
experiments=$(dirname -- "$exp")
repo=$(dirname -- "$experiments")
workspace=$(cd -- "$repo/../.." && pwd)
ref="$workspace/slices-inverse-generation"
prior="$experiments/innovation2-cross-wave5"
source "$ref/.rebuild_local/activate-cpu.sh"
block="$1"
arm="$2"
out="$exp/raw/live-$block-$arm"
[[ -f "$out/runtime.json" ]] && exit 0
read -r weights seed < <(python -B - "$prior/config/live-seal.json" "$block" <<'PY'
import json
import sys
with open(sys.argv[1]) as file:
    block=json.load(file)['rosters'][sys.argv[2]]
print(block['checkpoint'],block['seed'])
PY
)
parameters=()
case "$arm" in
 fixed) decoder="$experiments/innovation2-wave8/src/split_device.py" ;;
 native) decoder="$exp/src/native_live.py" ;;
 joint) decoder="$exp/src/native_live.py"; parameters=(--exact-load) ;;
 *) exit 2 ;;
esac
echo "$block $arm starts"
taskset -c 0,2,4,6,8,10,12,14,16 python -B "$experiments/innovation2-wave7/src/shared_geometry.py" \
  "$experiments/GPU_RECON_4090" "$ref" fenced "$out-generate" "$out" \
  --roster "$prior/config/roster-$block.json" --pools 8 --workers 6 --arm b3 --generate \
  taskset -c 16 env -u CUDA_VISIBLE_DEVICES -u NVIDIA_VISIBLE_DEVICES "$ref/.venv-gpu/bin/python" \
  -Bu "$decoder" "${parameters[@]}" "$repo" "$ref" "$prior/config/roster-$block.json" "$out-generate" \
  --mode bucket8 --publish-directly --batch 3 --targets 8 --base-seed "$weights" --seed "$seed" > "$out.log" 2>&1
echo "$block $arm complete"
