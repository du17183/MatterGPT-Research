#!/usr/bin/env bash
set -euo pipefail
wave=$(cd -- "$(dirname -- "$0")/.." && pwd)
repo=$(cd -- "$wave/../.." && pwd)
root=$(cd -- "$repo/../.." && pwd)
ref="$root/slices-inverse-generation"
w5="$repo/experiments/innovation2-wave5"
w7="$repo/experiments/innovation2-wave7"
source "$ref/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
label="$1"
block="$2"
weights="$3"
seed="$4"
count="$5"
shift 5
roster="$wave/config/362-roster-$block.json"
for arm in "$@"; do
  out="$wave/raw/$label-$block-$arm"
  gen="$out-generate"
  workers=6
  decoder="$w5/src/device_graph.py"
  options=()
  case "$arm" in
    fenced) engine=("$w7/src/staged_bootstrap.py");;
    shared) engine=("$w7/src/shared_geometry.py");;
    adaptive|route) engine=("$wave/src/adaptive_runtime.py" "$arm"); workers=8;;
    tree) engine=("$wave/src/warm_tree.py"); workers=8; decoder="$wave/src/model_pulse.py";;
    split|split-sync)
      engine=("$wave/src/adaptive_runtime.py" adaptive)
      workers=8
      decoder="$wave/src/split_device.py"
      if [[ "$arm" == split-sync ]]; then options+=(--sync-native); fi
      ;;
    pressure|pressure-split|static-split)
      workers=9
      policy=pressure
      decoder="$wave/src/model_pulse.py"
      if [[ "$arm" != pressure ]]; then decoder="$wave/src/split_device.py"; fi
      if [[ "$arm" == static-split ]]; then policy=static; fi
      engine=("$wave/src/pressure_runtime.py" "$policy")
      ;;
    *) printf 'Unknown arm %s\n' "$arm" >&2; exit 2;;
  esac
  printf '%s %s %s begins\n' "$label" "$block" "$arm"
  taskset -c 0,2,4,6,8,10,12,14,16 python -B "${engine[@]}" \
     "$repo/experiments/GPU_RECON_4090" "$ref" fenced "$gen" "$out" \
     --roster "$roster" --pools "$count" --workers "$workers" --arm b3 --generate \
     taskset -c 16 "$ref/.venv-gpu/bin/python" -Bu "$decoder" \
     "$repo" "$ref" "$roster" "$gen" --mode bucket8 --publish-directly --batch 3 --targets "$count" \
     --base-seed "$weights" --seed "$seed" "${options[@]}" >"$out.log" 2>&1
done
