#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
unset PYTHONPATH EXTRACT
PY="${PY:-python3}"
"$PY" -IB scripts/recheck.py
"$PY" -IB slices-inverse-generation/tests/test_cpu.py
"$PY" -IB slices-inverse-generation/scripts/replay_p115.py
"$PY" -IB tests/core_cpu.py
cd outputs/Thesis_R5_Linux
mkdir -p results
for sc in statistics_r5 support_r5 trace_checks_r5; do
  "$PY" -IB "scripts/$sc.py"
done
