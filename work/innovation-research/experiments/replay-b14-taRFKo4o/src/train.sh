#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
sha256sum --quiet -c config/frozen.sha256 config/before_training.sha256
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONNOUSERSITE=1
nvidia-smi >logs/before_training.txt
timeout 43195s ../../../../slices-inverse-generation/.venv-gpu/bin/python -Bu src/train.py 2>&1 | tee -a logs/train.log
