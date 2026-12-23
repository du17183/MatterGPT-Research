#!/usr/bin/env bash
set -euo pipefail
exp=$(cd -- "$(dirname -- "$0")/.." && pwd)
experiments=$(dirname -- "$exp")
repo=$(dirname -- "$experiments")
root=$(cd -- "$repo/../.." && pwd)
ref="$root/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLCONFIGDIR="$exp/data/mpl"
cd "$exp"
sha256sum --quiet -c config/GENERATION_SHA256SUMS
while read -r block weights seed; do
  roster="$exp/config/roster-$block.json"
  out="$exp/raw/block-$block"
  if [ -f "$out/runtime.json" ] && [ -f "$out/startup_schedule.json" ]; then
    continue
  fi
  printf 'Q01 block %s starts\n' "$block"
  taskset -c 0,2,4,6,8,10,12,14,16 python -B "$exp/src/reconstruct_all.py" \
    "$experiments/GPU_RECON_4090" "$ref" fenced "$out-generate" "$out" \
    --roster "$roster" --pools 8 --workers 6 --arm b3 --generate \
    taskset -c 16 env -u CUDA_VISIBLE_DEVICES -u NVIDIA_VISIBLE_DEVICES "$ref/.venv-gpu/bin/python" \
    -Bu "$experiments/innovation2-wave8/src/split_device.py" "$repo" "$ref" "$roster" "$out-generate" \
    --mode bucket8 --publish-directly --batch 6 --targets 8 --base-seed "$weights" --seed "$seed" \
    >"$out.log" 2>&1
done <config/blocks.txt
