#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exp="$PWD"; experiments=$(dirname "$exp"); repo=$(dirname "$experiments")
ref="$(cd "$repo/../.." && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
block="$1"; arm="$2"; k="$3"
out="$exp/raw/live-$block-$k-$arm"
[[ -f "$out/runtime.json" ]] && exit 0
read -r weights trial_seed < <(python -B - "$exp/config/live-seal.json" "$block" "$k" <<'PY'
import json,sys,hashlib,pathlib
p=pathlib.Path(sys.argv[1]);r=json.loads(p.read_bytes())['rosters'][sys.argv[2]]
assert hashlib.sha256((p.parent/('roster-'+sys.argv[2]+'.json')).read_bytes()).hexdigest()==r['sha256']
print(r['checkpoint'],r['seeds'][int(sys.argv[3])])
PY
)
parameters=()
batch=6
case "$arm" in
 fixed) decoder="$experiments/innovation2-wave8/src/split_device.py"; batch=3 ;;
 six) decoder="$experiments/innovation2-routing-ablation/src/pool_decode.py"; parameters=(s0n6g1) ;;
 *) decoder="$exp/src/live.py"; parameters=("$arm") ;;
esac
echo "$block $trial_seed $arm starts"
launcher="$experiments/innovation2-wave7/src/shared_geometry.py"
launch_args=()
if [[ "$arm" == I11 || "$arm" == ancestor || "$arm" == energy ]]; then
  launch_args=(lazy)
  if [[ "$arm" == I11 ]]; then launch_args=(joint); fi
  launcher="$exp/I11/algorithm.py"
  if [[ "$arm" == ancestor ]]; then launcher="$experiments/innovation2-batch03/I11/algorithm.py"; launch_args=(joint); fi
  decoder="$experiments/innovation2-routing-ablation/src/pool_decode.py"
  parameters=(s0n6g1)
fi
taskset -c 0,2,4,6,8,10,12,14,16 python -B "$launcher" "${launch_args[@]}" \
  "$experiments/GPU_RECON_4090" "$ref" fenced "$out-generate" "$out" \
  --roster "$exp/config/roster-$block.json" --pools 8 --workers 6 --arm b3 --generate \
  taskset -c 16 env -u CUDA_VISIBLE_DEVICES -u NVIDIA_VISIBLE_DEVICES "$ref/.venv-gpu/bin/python" \
  -Bu "$decoder" "${parameters[@]}" "$repo" "$ref" "$exp/config/roster-$block.json" "$out-generate" \
  --mode bucket8 --publish-directly --batch "$batch" --targets 8 --base-seed "$weights" --seed "$trial_seed" > "$out.log" 2>&1
echo "$block $trial_seed $arm complete"
