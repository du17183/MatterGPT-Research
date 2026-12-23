#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
arm=$1
if [[ "$arm" != B1 && "$arm" != B2 ]]; then exit 2; fi
gpu=$2
steps=${3:-6000}
seed=${4:-18001}
device="cuda"
mkdir -p logs/cache
name="$arm-$seed"
exec >"logs/$name.host.log" 2>&1
date -Iseconds
hostname
sha256sum -c data/prereg.sha256
[[ -f data/domain.json ]] && [[ -f data/graphs.npz ]]
[[ "$arm" == B1 ]] || [[ -f data/B2_CPU_RELEASE ]]
nvidia-smi --query-gpu=index,uuid,name,memory.used,utilization.gpu --format=csv,noheader,nounits
nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory --format=csv,noheader,nounits
read -r uuid occupied < <(nvidia-smi -i "$gpu" --query-gpu=uuid,memory.used --format=csv,noheader,nounits | tr -d ',')
[[ "$uuid" == GPU-* && "$occupied" -le 32 ]]
if nvidia-smi --query-compute-apps=gpu_uuid,pid --format=csv,noheader | cut -d, -f1 | grep -Fxq "$uuid"; then
    echo 'STOP: device is occupied'; exit 1
fi
trap 'date -Iseconds; nvidia-smi -i "$gpu" --query-gpu=uuid,memory.used,utilization.gpu --format=csv,noheader; nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory --format=csv,noheader' EXIT
export CUDA_VISIBLE_DEVICES="$uuid" P184_GPU_UUID="$uuid" PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1
export XDG_CACHE_HOME="$PWD/logs/cache" CUDA_CACHE_PATH="$PWD/logs/cache/cuda-$arm" TORCH_HOME="$PWD/logs/cache/torch"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
echo "hold_start=$(date +%s.%N)"
/usr/bin/time -v -o "logs/$name.resources.txt" timeout -k 30 14370 ../../environment/.venv/bin/python -B -u src/train184.py --arm "$arm" --device "$device" --steps "$steps" --seed "$seed"
echo "hold_end=$(date +%s.%N)"
