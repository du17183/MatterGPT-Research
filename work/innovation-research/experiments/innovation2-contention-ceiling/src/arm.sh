#!/usr/bin/env bash
set -euo pipefail
exp=$(cd -- "$(dirname -- "$0")/.." && pwd)
experiments=$(dirname -- "$exp")
repo=$(dirname -- "$experiments")
root=$(cd -- "$repo/../.." && pwd)
ref="$root/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLCONFIGDIR="$exp/data/mpl"
repeat="$1"
block="$2"
weights="$3"
seed="$4"
count="$5"
arm="$6"
out="$exp/raw/$repeat-$block-$arm"
export SWEEP_B3_CAP="${arm:1:1}" SWEEP_GFN_CAP="${arm:3:1}"
printf '%s %s %s begins\n' "$repeat" "$block" "$arm"
taskset -c 30 python -B "$exp/src/sample_host.py" "$out.telemetry.jsonl" &
sampler=$!
trap 'kill "$sampler" 2>/dev/null || true; wait "$sampler" 2>/dev/null || true' EXIT
taskset -c 0,2,4,6,8,10,12,14,16 python -B "$exp/src/stage_sweep.py" \
  "$experiments/GPU_RECON_4090" "$ref" fenced "$out-generate" "$out" \
  --roster "$exp/config/roster-$block.json" --pools "$count" --workers 6 --arm b3 --generate \
  taskset -c 16 "$ref/.venv-gpu/bin/python" -Bu "$experiments/innovation2-wave8/src/split_device.py" \
  "$repo" "$ref" "$exp/config/roster-$block.json" "$out-generate" --mode bucket8 --publish-directly --batch 3 \
  --targets "$count" --base-seed "$weights" --seed "$seed" >"$out.log" 2>&1
