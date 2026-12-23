#!/usr/bin/env bash
set -euo pipefail
exp=$(cd -- "$(dirname -- "$0")/.." && pwd)
experiments=$(dirname -- "$exp")
repo=$(dirname -- "$experiments")
root=$(cd -- "$repo/../.." && pwd)
ref="$root/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
phase="$1"
block="$2"
weights="$3"
seed="$4"
count="$5"
arm="$6"
out="$exp/raw/$phase-$block-$arm"
baseline_engine="$experiments/innovation2-wave7/src"
engine="$baseline_engine/shared_geometry.py"
decoder="$experiments/innovation2-wave5/src/device_graph.py"
split="$experiments/innovation2-wave8/src/split_device.py"
options=()
decoder_args=()
batch=3
case "$arm" in
  shared) ;;
  fenced) engine="$baseline_engine/staged_bootstrap.py";;
  fixed) decoder="$split";;
  matched6|reserve6|proposed)
    decoder="$exp/src/pool_decode.py"
    decoder_args+=("$arm")
    batch=6;;
  fixed-sync) decoder="$split"; options+=(--sync-native);;
  fixed-inline)
    decoder="$experiments/innovation2-r3/src/ablate_decoder.py"
    options+=(--materialization 1 --parallel-validation 0);;
  *) printf 'Unknown arm %s\n' "$arm" >&2; exit 2;;
esac
printf '%s %s %s begins\n' "$phase" "$block" "$arm"
taskset -c 0,2,4,6,8,10,12,14,16 python -B "$engine" \
  "$experiments/GPU_RECON_4090" "$ref" fenced "$out-generate" "$out" \
  --roster "$exp/config/roster-$block.json" --pools "$count" --workers 6 --arm b3 --generate \
  taskset -c 16 "$ref/.venv-gpu/bin/python" -Bu "$decoder" "${decoder_args[@]}" \
  "$repo" "$ref" "$exp/config/roster-$block.json" "$out-generate" --mode bucket8 --publish-directly --batch "$batch" \
  --targets "$count" --base-seed "$weights" --seed "$seed" "${options[@]}" >"$out.log" 2>&1
