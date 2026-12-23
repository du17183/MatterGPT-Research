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
    order=(shared paced fenced)
    seed=997360
    weights=9303
  else
    order=(fenced paced shared)
    seed=997460
    weights=9302
  fi
  roster="$wave/config/360-prospective-$block.json"
  for arm in "${order[@]}"; do
    out="$wave/raw/360-live-$block-$arm"
    gen="$out-generate"
    case "$arm" in
      fenced) engine=("$wave/src/staged_bootstrap.py");;
      shared) engine=("$wave/src/shared_geometry.py");;
      paced) engine=("$wave/src/shared_geometry.py" paced);;
    esac
    taskset -c 0,2,4,6,8,10,12,14,16 python -B "${engine[@]}" \
      "$repo/experiments/GPU_RECON_4090" "$ref" fenced "$gen" "$out" \
      --roster "$roster" --pools 8 --workers 6 --arm b3 --generate \
      taskset -c 16 "$ref/.venv-gpu/bin/python" -Bu "$w5/src/device_graph.py" \
      "$repo" "$ref" "$roster" "$gen" --mode bucket8 --publish-directly --batch 3 --targets 8 \
      --base-seed "$weights" --seed "$seed" >"$out.log" 2>&1
  done
done
