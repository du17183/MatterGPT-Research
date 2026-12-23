#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
(cd ../innovation2-batch14 && sha256sum --quiet -c config/*.sha256)
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
env -u CUDA_VISIBLE_DEVICES -u NVIDIA_VISIBLE_DEVICES ../../../../slices-inverse-generation/.venv-gpu/bin/python -Bu src/recover.py 2>&1 | tee logs/recover.log
