#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum --quiet -c config/preprobe.sha256 config/size.sha256
export CUBLAS_WORKSPACE_CONFIG=:4096:8 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONNOUSERSITE=1
timeout 150s ../../../../slices-inverse-generation/.venv-gpu/bin/python -Bu src/size_control.py 2>&1 | tee logs/control.log
