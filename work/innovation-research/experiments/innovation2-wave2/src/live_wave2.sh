#!/usr/bin/env bash
set -euo pipefail
e=$(cd -- "$(dirname -- "$0")/.." && pwd)
repo=$(cd -- "$e/../.." && pwd)
home_dir=$(cd -- "$repo/../.." && pwd)
g="$repo/experiments/GPU_RECON_4090"
ref="$home_dir/slices-inverse-generation"
up="$ref/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
weights="$ref/local_runs/run-fetch-resumed/assets/weights"
source "$ref/.rebuild_local/activate-cpu.sh"
orders=("warm proxy-pool proxy-stream" "proxy-pool proxy-stream warm" "proxy-stream warm proxy-pool")
for block in 1 2 3; do
  roster="$e/config/052_live_roster_$block.json"
  for mode in ${orders[block-1]}; do
    out="$e/raw/052-live-$block-$mode"
    taskset -c 0,2,4,6,8,10,12 python -B "$e/src/pipeline_adapter.py" \
      "$g" "$ref" "$mode" "$out-gen" "$out" --roster "$roster" --pools 4 --workers 4 --pool-limit 3 \
      --arm b3 --generate taskset -c 12 "$ref/.venv-gpu/bin/python" -B "$g/source/generate.py" \
      "$repo" "$g" "$up" "$weights" --sizes 6,6,6,6 --queue "$roster" --output "$out-gen" > "$out.log" 2>&1
  done
done
