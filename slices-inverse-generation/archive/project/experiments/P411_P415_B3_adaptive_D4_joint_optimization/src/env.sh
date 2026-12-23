#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
ex=$(dirname "$root")
project=$(dirname "$ex")
mkdir -p "$root/runtime"/{mpl,tmp}
export CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES="" DGLBACKEND=pytorch PYTHONHASHSEED=0
export OMP_NUM_THREADS=1 OMP_THREAD_LIMIT=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1 MPLBACKEND=Agg
export MPLCONFIGDIR="$root/runtime/mpl" TMPDIR="$root/runtime/tmp"
export PYTHONPATH="$root/src:$ex/P111_diversity_preserving_generation/src:$ex/P38_token_level_diversity_attribution/src"
exec "$project/environment/.venv/bin/python" -u "$@"
