#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
stage="$1"
shift
export CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=ignore OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export MPLCONFIGDIR="$PWD/logs/mplcache"
export PYTHONPATH="$PWD/../../repositories/SLICES-v4.0.2/src:@DIAGNOSTIC_ROOT@/runtime/deps"
exec /usr/bin/time -v -o "logs/$stage.resources.txt" timeout "${P124_STAGE_CAP_S:-600}" ../../environment/.venv/bin/python -u "$@" > "logs/$stage.log" 2>&1
