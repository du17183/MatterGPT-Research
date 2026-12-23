#!/usr/bin/env bash
set -euo pipefail
wave=$(cd -- "$(dirname -- "$0")/.." && pwd)
repo=$(cd -- "$wave/../.." && pwd)
root=$(cd -- "$repo/../.." && pwd)
ref="$root/slices-inverse-generation"
w5="$repo/experiments/innovation2-wave5"
w7="$repo/experiments/innovation2-wave7"
w8="$repo/experiments/innovation2-wave8"
source "$ref/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
label="$1"
block="$2"
weights="$3"
seed="$4"
count="$5"
arm="$6"
out="$wave/raw/$label-$block-$arm"
gen="$out-generate"
workers=6
decoder="$w5/src/device_graph.py"
options=()
case "$arm" in
  fenced) engine=("$w7/src/staged_bootstrap.py");;
  shared) engine=("$w7/src/shared_geometry.py");;
  split) engine=("$w8/src/adaptive_runtime.py" adaptive); workers=8; decoder="$w8/src/split_device.py";;
  readiness) engine=("$wave/src/readiness_runtime.py"); workers=9; decoder="$w8/src/split_device.py";;
  cost) engine=("$wave/src/cost_runtime.py"); workers=9; decoder="$w8/src/split_device.py";;
  sync)
    engine=("$wave/src/readiness_runtime.py"); workers=9; decoder="$w8/src/split_device.py"
    if [[ "$label" == cost-ablation ]]; then engine=("$wave/src/cost_runtime.py"); fi
    options+=(--sync-native);;
  t?v?a?)
    if [[ "$arm" == *a1 ]]; then engine=("$wave/src/readiness_runtime.py"); workers=9
    else engine=("$w7/src/shared_geometry.py"); fi
    if [[ "$label" == cost-ablation && "$arm" == *a1 ]]; then engine=("$wave/src/cost_runtime.py"); fi
    case "$arm" in
      t0v0a?) ;;
      t1v1a?) decoder="$w8/src/split_device.py";;
      *) decoder="$wave/src/ablate_decoder.py"
         options+=(--materialization "${arm:1:1}" --parallel-validation "${arm:3:1}");;
    esac
    ;;
  *) printf 'Unknown arm %s\n' "$arm" >&2; exit 2;;
esac
printf '%s %s %s begins\n' "$label" "$block" "$arm"
taskset -c 0,2,4,6,8,10,12,14,16 python -B "${engine[@]}" \
  "$repo/experiments/GPU_RECON_4090" "$ref" fenced "$gen" "$out" \
  --roster "$wave/config/roster-$block.json" --pools "$count" --workers "$workers" --arm b3 --generate \
  taskset -c 16 "$ref/.venv-gpu/bin/python" -Bu "$decoder" \
  "$repo" "$ref" "$wave/config/roster-$block.json" "$gen" --mode bucket8 --publish-directly --batch 3 \
  --targets "$count" --base-seed "$weights" --seed "$seed" "${options[@]}" >"$out.log" 2>&1
