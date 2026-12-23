#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
gpu=$1
label=$2
secs=$3
shift 3
[[ ! -e "logs/$label.host.log" ]]
exec >"logs/$label.host.log" 2>&1
hostname
date -Iseconds
sha256sum -c data/prereg.sha256
u=$(nvidia-smi -i "$gpu" --query-gpu=uuid --format=csv,noheader)
[[ "$u" == GPU-* ]]
nvidia-smi --query-gpu=index,uuid,name,memory.used,utilization.gpu --format=csv,noheader,nounits
nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory --format=csv,noheader,nounits
[[ $(nvidia-smi -i "$gpu" --query-gpu=memory.used --format=csv,noheader,nounits) -le 32 ]]
if nvidia-smi --query-compute-apps=gpu_uuid,pid --format=csv,noheader | cut -d, -f1 | grep -Fxq "$u"; then exit 1; fi
export P189_GPU_UUID="$u" P159S_SCOPE_TIMEOUT_S=$((secs-20))
echo "hold_start=$(date +%s.%N)"
trap 'echo "hold_end=$(date +%s.%N)"; nvidia-smi -i "$gpu" --query-gpu=uuid,memory.used,utilization.gpu --format=csv,noheader' EXIT
timeout -k 15 "$secs" bash src/runtime189.sh "gpu_$label" "$@"
