#!/usr/bin/env bash
set -euo pipefail
base=$(cd -- "$(dirname -- "$0")" && pwd)
cd "$base"
sha256sum --quiet -c SHA256SUMS
tmp=$(mktemp -d)
cp -a src config "$tmp/"
cd "$tmp"
echo "Isolated CPU replay $tmp"
mkdir raw results
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$tmp/mpl"
python -B src/reproduce.py "$base"
