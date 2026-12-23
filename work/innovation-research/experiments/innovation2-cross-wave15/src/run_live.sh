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
tag="${3:-live}"
out="$exp/raw/$tag-$block-$arm"
[[ -f "$out/runtime.json" ]] && exit 0
read -r weights seed < <(python -B - "$exp/config/live-seal.json" "$block" <<'PY'
import json
import sys
with open(sys.argv[1]) as file:
    block=json.load(file)['rosters'][sys.argv[2]]
print(block['checkpoint'],block['seed'])
PY
)
parameters=()
batch=6
case "$arm" in
 fixed) decoder="$experiments/innovation2-wave8/src/split_device.py"; batch=3 ;;
 six) decoder="$experiments/innovation2-routing-ablation/src/pool_decode.py"; parameters=(s0n6g1) ;;
 prompt-fit) decoder="$experiments/innovation2-cross-wave14/src/prompt_fit_live.py" ;;
 fused) decoder="$exp/src/fused_live.py" ;;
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
