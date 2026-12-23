#!/usr/bin/env bash
set -euo pipefail
exp=$(cd "$(dirname "$0")/.." && pwd)
workspace=$(cd "$exp/../../../.." && pwd)
test -s "$exp/raw/train-result.json"
test -s "$exp/data/editor-best.pt"
exec 9>"/tmp/mattergpt-w41-gpu.lock"
flock -n 9
if ! nvidia-smi --query-compute-apps=process_name --format=csv,noheader | awk 'NF && $0 != "/opt/uuyc/bin/uuyc_server" {busy=1} END {exit busy}'; then
  printf 'Other GPU compute detected.\n' >&2
  exit 4
fi
trap 'nvidia-smi --query-compute-apps=pid,process_name,used_gpu_memory --format=csv,noheader > "$exp/raw/gpu-after-benchmark.log"' EXIT
env MPLCONFIGDIR=/tmp OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=410022 \
 "$workspace/slices-inverse-generation/.venv-gpu/bin/python" -Bu "$exp/src/benchmark.py" > "$exp/raw/benchmark.log" 2>&1
