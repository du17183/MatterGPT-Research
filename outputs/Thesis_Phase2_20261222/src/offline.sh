#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PY:-python3}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
tmp=$(mktemp -d)
trap 'rm -f "$tmp"/results/*.csv; rmdir "$tmp"/results; unlink "$tmp"/raw; rmdir "$tmp"' EXIT
mkdir "$tmp"/results
ln -s "$PWD"/raw "$tmp"/raw
p=$PWD/src
(cd "$tmp"; "$PY" -B "$p/statistics_phase2.py"; "$PY" -B "$p/crosscheck.py")
for f in results/*.csv;do cmp "$f" "$tmp/$f";done
echo OFFLINE_CSV_REPLAY_OK

