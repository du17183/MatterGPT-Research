#!/usr/bin/env bash
set -euo pipefail
wave=$(cd -- "$(dirname -- "$0")/.." && pwd)
repo=$(cd -- "$wave/../.." && pwd)
root=$(cd -- "$repo/../.." && pwd)
ref="$root/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1

for block in a b; do
  if [[ "$block" == a ]]; then
    order=(bucket8 grouped)
    seed=986353
    weights=9303
  else
    order=(grouped bucket8)
    seed=986453
    weights=9302
  fi
  roster="$wave/config/353-live-new-$block.json"
  for arm in "${order[@]}"; do
    out="$wave/raw/353-live-$block-$arm"
    gen="$out-generate"
    taskset -c 0,2,4,6,8,10,12,14,16 python -B "$wave/src/staged_bootstrap.py" \
      "$repo/experiments/GPU_RECON_4090" "$ref" staged "$gen" "$out" \
      --roster "$roster" --pools 8 --workers 6 --arm b3 --generate \
      taskset -c 16 "$ref/.venv-gpu/bin/python" -Bu "$wave/src/grouped_device.py" \
      "$repo" "$ref" "$roster" "$gen" --mode "$arm" --draws 3 --groups 4 --weights "$weights" --seed "$seed" \
      >"$out.log" 2>&1
  done
done
