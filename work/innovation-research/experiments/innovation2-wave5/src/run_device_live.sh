#!/usr/bin/env bash
set -euo pipefail

wave=$(cd -- "$(dirname -- "$0")/.." && pwd)
repo=$(cd -- "$wave/../.." && pwd)
root=$(cd -- "$repo/../.." && pwd)
ref="$root/slices-inverse-generation"
w2="$repo/experiments/innovation2-wave2"
source "$ref/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for block in 0 1; do
  roster="$wave/config/236-online-roster-$block.json"
  seed=$((946230+100*block))
  if ((block==0)); then order=(host bucket8); else order=(bucket8 host); fi
  for arm in "${order[@]}"; do
    out="$wave/raw/236-live-$block-$arm"
    gen="$wave/raw/236-live-$block-$arm-generate"
    taskset -c 0,2,4,6,8,10,12,14,16 python -B "$w2/src/pipeline_adapter.py"       "$repo/experiments/GPU_RECON_4090" "$ref" stream-d4-warm "$gen" "$out"       --roster "$roster" --pools 8 --workers 6 --arm b3 --generate       taskset -c 16 "$ref/.venv-gpu/bin/python" -Bu "$wave/src/device_graph.py"       "$repo" "$ref" "$roster" "$gen" --mode "$arm" --publish-directly --batch 3 --targets 8       --base-seed "$((9303-block))" --seed "$seed" >"$out.log" 2>&1
  done
done
