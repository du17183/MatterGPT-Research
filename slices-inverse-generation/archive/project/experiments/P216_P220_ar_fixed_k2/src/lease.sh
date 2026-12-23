#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
gpu=$1
scope=$2
seconds=$3
[[ $scope == validation || $scope == discovery ]]
[[ $seconds =~ ^[0-9]+$ && $seconds -gt 60 && $seconds -le 7200 ]]
[[ $(hostname -s) == compute-1 || $(hostname -s) == compute-2 ]]
set -o noclobber
exec >"logs/gpu_${scope}.lease.log" 2>&1
date -Iseconds
nvidia-smi --query-gpu=index,uuid,name,memory.used,utilization.gpu --format=csv,noheader,nounits
apps=$(nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory --format=csv,noheader,nounits)
printf '%s\n' "$apps"
IFS=',' read -r uuid name mem util < <(nvidia-smi -i "$gpu" --query-gpu=uuid,name,memory.used,utilization.gpu --format=csv,noheader,nounits)
[[ $uuid == GPU-* && $name == *H20* && $mem -le 32 && $util -eq 0 ]]
if printf '%s\n' "$apps" | cut -d, -f1 | grep -Fxq "$uuid"; then exit 1; fi
if [[ $scope == discovery ]]; then
  previous=$(awk -F= '/^hold_start=/{s=$2}/^hold_end=/{e=$2}END{if(e>s)print int(e-s)+1;else exit 1}' logs/gpu_validation.lease.log)
  [[ $((previous+seconds)) -le 7200 ]]
  [[ -s manifests/strategy_lock.json ]]
else
  [[ ! -e logs/gpu_discovery.lease.log ]]
fi
export P218_GPU_UUID="$uuid" P159S_SCOPE_TIMEOUT_S=$((seconds-20))
echo "hold_start=$(date +%s.%N)"
trap 'echo "hold_end=$(date +%s.%N)"; nvidia-smi -i "$gpu" --query-gpu=uuid,memory.used,utilization.gpu --format=csv,noheader' EXIT
timeout -k 12 "$((seconds-12))" bash src/runtime.sh "gpu_$scope" src/pilot.py "$scope"
