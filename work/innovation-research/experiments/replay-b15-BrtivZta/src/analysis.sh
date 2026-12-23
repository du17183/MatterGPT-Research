#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$PWD/logs/cpu-mpl" CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES="" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
sha256sum --quiet -c config/before_live.sha256 config/prepanel.sha256
cmp logs/schedule.log config/schedule.txt
python -Bu src/score15.py
python -Bu src/matches.py
python -Bu src/paired.py
python -Bu src/quality.py
python -Bu src/recheck.py
python -Bu src/validate.py
