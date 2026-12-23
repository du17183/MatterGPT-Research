#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum --quiet -c config/preprobe.sha256
export CUBLAS_WORKSPACE_CONFIG=:4096:8
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONNOUSERSITE=1
timeout 300s ../../../../slices-inverse-generation/.venv-gpu/bin/python -Bu src/probe.py 2>&1 | tee logs/probe.log
