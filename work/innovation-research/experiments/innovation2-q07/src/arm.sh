#!/usr/bin/env bash
set -euo pipefail
exp=$(cd -- "$(dirname -- "$0")/.." && pwd)
experiments=$(dirname -- "$exp")
repo=$(dirname -- "$experiments")
root=$(cd -- "$repo/../.." && pwd)
ref="$root/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLCONFIGDIR="$exp/data/mpl"
phase="$1"
block="$2"
weights="$3"
seed="$4"
count="$5"
arm="$6"
out="$exp/raw/$phase-$block-$arm"
printf '%s %s %s begins\n' "$phase" "$block" "$arm"
taskset -c 0,2,4,6,8,10,12,14,16 python -B "$experiments/innovation2-wave7/src/shared_geometry.py" \
  "$experiments/GPU_RECON_4090" "$ref" fenced "$out-generate" "$out" \
  --roster "$exp/config/roster-$block.json" --pools "$count" --workers 6 --arm b3 --generate \
  taskset -c 16 env -u CUDA_VISIBLE_DEVICES -u NVIDIA_VISIBLE_DEVICES "$ref/.venv-gpu/bin/python" \
  -Bu "$exp/src/peer_decode.py" "$arm" "$repo" "$ref" "$exp/config/roster-$block.json" "$out-generate" \
  --mode bucket8 --publish-directly --batch 6 --targets "$count" --base-seed "$weights" --seed "$seed" >"$out.log" 2>&1
