#!/bin/bash
set -euo pipefail
W=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
ROOT=$(cd "$W/../../../.." && pwd)
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' SLICES_DEVICE=cpu HF_HUB_OFFLINE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 BLIS_NUM_THREADS=1
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=44001
export PATH="$ROOT/work/gcc-bootstrap/tool/usr/bin:$PATH" LD_LIBRARY_PATH="$ROOT/work/gcc-bootstrap/tool/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export MPLCONFIGDIR="$W/env/mpl" XDG_CACHE_HOME="$W/env/cache"
export UV_CACHE_DIR="$ROOT/work/uv-bootstrap/cache"
export W ROOT
