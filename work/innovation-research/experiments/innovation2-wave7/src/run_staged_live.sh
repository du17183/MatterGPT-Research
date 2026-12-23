#!/usr/bin/env bash
set -euo pipefail
wave=$(cd -- "$(dirname -- "$0")/.." && pwd)
repo=$(cd -- "$wave/../.." && pwd)
root=$(cd -- "$repo/../.." && pwd)
ref="$root/slices-inverse-generation"
w5="$repo/experiments/innovation2-wave5"
source "$ref/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1

for block in a b; do
  if [[ "$block" == a ]]; then
    order=(lazy-host staged-bucket8 lazy-bucket8 staged-host)
    seed=981336
    base=9303
  else
    order=(staged-host lazy-bucket8 staged-bucket8 lazy-host)
    seed=981436
    base=9302
  fi
  roster="$wave/config/236-live-new-$block.json"
  for arm in "${order[@]}"; do
    schedule="${arm%%-*}"
    gpu="${arm#*-}"
    out="$wave/raw/336-live-$block-$arm"
    gen="$out-generate"
    taskset -c 0,2,4,6,8,10,12,14,16 python -B "$wave/src/staged_bootstrap.py"       "$repo/experiments/GPU_RECON_4090" "$ref" "$schedule" "$gen" "$out"       --roster "$roster" --pools 8 --workers 6 --arm b3 --generate       taskset -c 16 "$ref/.venv-gpu/bin/python" -Bu "$w5/src/device_graph.py"       "$repo" "$ref" "$roster" "$gen" --mode "$gpu" --publish-directly --batch 3 --targets 8       --base-seed "$base" --seed "$seed" >"$out.log" 2>&1
  done
done
