#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
for k in b3 d4; do taskset -c 10 python -B -X importtime src/import_cost.py "$k" > "logs/$k.out" 2> "logs/$k.imports"; done
python -B src/import_cost.py
