#!/usr/bin/env bash
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
export EXPDIR=${1:-$(dirname -- "$src")}
EXPDIR=$(cd "$EXPDIR" && pwd)
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
job=$(mktemp -d)
echo "Fresh replay $job"
export MPLCONFIGDIR="$job/mpl"
cp -r "$src"/{src,config,raw} "$job/"
cd "$job"
mkdir results logs
for s in ledger features upper policy score check; do
 python -B "src/$s.py" 2>&1 | tee "logs/$s.log"
done
for f in results/* Cases.md; do cmp "$src/$f" "$f";done
echo 'PASS full deterministic CPU replay of all tables and target ledger.'
