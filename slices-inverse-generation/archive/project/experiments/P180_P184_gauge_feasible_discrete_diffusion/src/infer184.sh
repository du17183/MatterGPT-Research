#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
gpu=$1
phase=$2
[[ "$phase" == validation || "$phase" == discovery ]]
test -s P183_gpu_training/B1_18001_gpu_status.json
test -s P183_gpu_training/B2_18001_gpu_status.json
test ! -e "logs/$phase.host.log"
exec >"logs/$phase.host.log" 2>&1
hostname
date -Iseconds
sha256sum -c data/prereg.sha256
sha256sum -c data/B2_CPU_RELEASE
nvidia-smi --query-gpu=index,uuid,name,memory.used,utilization.gpu --format=csv,noheader
nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory --format=csv,noheader
read -r uuid occupied < <(nvidia-smi -i "$gpu" --query-gpu=uuid,memory.used --format=csv,noheader,nounits | tr -d ',')
[[ "$uuid" == GPU-* && "$occupied" -le 32 ]]
if nvidia-smi --query-compute-apps=gpu_uuid,pid --format=csv,noheader | cut -d, -f1 | grep -Fxq "$uuid"; then exit 1; fi
export P184_GPU_UUID="$uuid" P159S_SCOPE_TIMEOUT_S=7000
trap 'date -Iseconds; nvidia-smi -i "$gpu" --query-gpu=uuid,memory.used --format=csv,noheader; echo "hold_end=$(date +%s.%N)"' EXIT
echo "hold_start=$(date +%s.%N)"
timeout -k 25 7050 bash src/runtime184.sh "gpu_$phase" src/sample184.py "$phase"
