#!/usr/bin/env bash
set -euo pipefail
exp=$(cd "$(dirname "$0")/.." && pwd)
workspace=$(cd "$exp/../../../.." && pwd)
python="$workspace/slices-inverse-generation/.venv-gpu/bin/python"
cd "$workspace"
test -s "$exp/raw/cpu-validation.json"
if [[ -e "$exp/raw/train-start.json" ]]; then
  printf 'Training already started in this archive. Preserve the first-run evidence.\n' >&2
  exit 3
fi
exec 9>"/tmp/mattergpt-w41-gpu.lock"
flock -n 9
nvidia-smi --query-gpu=name,driver_version,memory.free --format=csv,noheader > "$exp/raw/gpu-before.log"
nvidia-smi --query-compute-apps=pid,process_name,used_gpu_memory --format=csv,noheader >> "$exp/raw/gpu-before.log"
if ! nvidia-smi --query-compute-apps=process_name --format=csv,noheader | awk 'NF && $0 != "/opt/uuyc/bin/uuyc_server" {busy=1} END {exit busy}'; then
  printf 'Other GPU compute detected.\n' >&2
  exit 4
fi
trap 'nvidia-smi --query-compute-apps=pid,process_name,used_gpu_memory --format=csv,noheader > "$exp/raw/gpu-after-training.log"' EXIT
env MPLCONFIGDIR=/tmp OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=410022 \
 timeout --signal=TERM 21600 "$python" -Bu "$exp/src/train.py" > "$exp/raw/train.log" 2>&1
