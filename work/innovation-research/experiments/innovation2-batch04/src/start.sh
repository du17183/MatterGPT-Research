#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
gp="$ref/.venv-gpu/bin/python"
source "$ref/.rebuild_local/activate-cpu.sh"
unset CUDA_VISIBLE_DEVICES NVIDIA_VISIBLE_DEVICES
timeout 180 "$gp" -Bu src/fit.py cuda >logs/fit.log 2>&1
"$gp" -Bu src/extra_checks.py >logs/extra.log 2>&1
timeout 240 taskset -c 16 "$gp" -Bu src/screen.py >logs/screen.log 2>&1
python -Bu src/assess.py > logs/initial.log 2>&1
python -Bu src/series.py >logs/series.log 2>&1
