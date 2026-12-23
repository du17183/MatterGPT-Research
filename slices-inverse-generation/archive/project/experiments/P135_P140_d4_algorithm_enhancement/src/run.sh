#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
stage=$1
shift
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore
export PYTHONPATH="$PWD/../../repositories/SLICES-v4.0.2/src:@WORKSPACE@/slices_baseline_diagnostic_20261120/runtime/deps"
export MPLCONFIGDIR="$PWD/logs/mplcache"
export XDG_CACHE_HOME="$PWD/logs/cache"
exec /usr/bin/time -v -o "logs/$stage.resources.txt" timeout 10800 ../../environment/.venv/bin/python -u "$@" >"logs/$stage.log" 2>&1
