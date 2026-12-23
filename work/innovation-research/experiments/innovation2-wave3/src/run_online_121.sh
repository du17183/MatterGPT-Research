#!/usr/bin/env bash
set -euo pipefail

wave=$(cd -- "$(dirname -- "$0")/.." && pwd)
repo=$(cd -- "$wave/../.." && pwd)
root=$(cd -- "$repo/../.." && pwd)
ref="$root/slices-inverse-generation"
wave2="$repo/experiments/innovation2-wave2"
wave4="$repo/experiments/innovation2-wave4"
source "$ref/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1

roster="$wave4/config/161-confirm-roster.json"
orders=("legacy-active fused-qkv packed" "packed fused-qkv legacy-active")
blocks=("$@")
if (("${#blocks[@]}" == 0)); then
  blocks=(0 1)
fi
for i in "${blocks[@]}"; do
  python3 - "$roster" "$wave/config/121-live-roster-$i.json" "$i" <<'PY'
import json
from pathlib import Path
import sys
source, target = map(Path, sys.argv[1:3])
i = int(sys.argv[3])
rows = json.loads(source.read_bytes())[4*i:4*(i+1)]
assert len(rows) == 4
target.write_text(json.dumps(rows, ensure_ascii=False, indent=2)+"\n")
PY
  current="$wave/config/121-live-roster-$i.json"
  for mode in ${orders[i]}; do
    out="$wave/raw/121-live-$i-$mode"
    gen="$wave/raw/121-live-$i-$mode-generation"
    taskset -c 0,2,4,6,8,10,12,14,16 python -B "$wave2/src/pipeline_adapter.py" \
      "$repo/experiments/GPU_RECON_4090" "$ref" stream-d4-warm "$gen" "$out" \
      --roster "$current" --pools 4 --workers 6 --arm b3 --generate \
      taskset -c 16 "$ref/.venv-gpu/bin/python" -Bu "$wave/src/paired_decode.py" \
      "$repo" "$ref" "$current" "$gen" --mode "$mode" --publish-directly --batches 6 \
      --base-seed 9302 --seed "$((880121+i*20))" --max-targets 4 >"$out.log" 2>&1
  done
done
