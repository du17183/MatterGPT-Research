#!/usr/bin/env bash
set -euo pipefail
e=$(cd -- "$(dirname -- "$0")/.." && pwd)
base=$(cd -- "$e/../../../.." && pwd)
ref="$base/slices-inverse-generation"
repo="$base/work/innovation-research"
up="$ref/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
w="$ref/local_runs/run-fetch-resumed/assets/weights"
label=$1
roster=$2
sizes=$3
num=$(awk -F, '{print NF}' <<< "$sizes")
out="$e/stage6_heterogeneous_pipeline"
mode=()
case "$label" in
    staged*|g01-staged*) mode=(--sequential-stages);;
    best-barrier*) mode=(--generation-barrier);;
    bounded*) mode=(--pool-limit 3);;
esac
exec python3 -B "$e/source/pipeline.py" "$out/$label-gen" "$out/$label" --roster "$roster" --pools "$num" \
  --workers 8 --gpu-sampling --arm "${P96_ARM:-b3}" "${mode[@]}" --generate "$ref/.venv-gpu/bin/python" -B "$e/source/generate.py" \
  "$repo" "$e" "$up" "$w" --sizes "$sizes" --queue "$roster" --output "$out/$label-gen"
