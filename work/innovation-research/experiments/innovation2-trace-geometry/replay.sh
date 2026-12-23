#!/usr/bin/env bash
set -euo pipefail
base=$(cd -- "$(dirname -- "$0")" && pwd)
cd "$base"
sha256sum --quiet -c SHA256SUMS
tmp=$(mktemp -d)
echo "Temporary directory $tmp"
cp -a src config "$tmp/"
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$tmp/mpl"
cd "$tmp"
mkdir raw results
python -B src/environment.py
cp "$base"/raw/W*_{input.json,trace.npz} raw/
python -B src/directions.py
sha256sum --quiet -c config/options.sha256
echo 'Verified candidate options before copying references'
for j in 45 46;do
 k=$((91-j))
 cp "$base/results/W${k}_scores.csv" results/
 python -B src/blind.py "$j"
 cmp "results/W${j}_blind.csv" "$base/results/W${j}_blind.csv"
 mv "results/W${k}_scores.csv" "$(mktemp)"
done
echo 'Cross-wave prediction verified without access to query scores'
cp "$base"/raw/W*_{truth.json,manifest.csv,sources.csv,audit.csv} raw/
python -B src/score.py
for name in interval_first centroid continuous analyze verify; do
 python -B "src/$name.py" > "$name.log"
done
for f in "$base"/results/*;do cmp "$f" "results/$(basename "$f")";done
echo 'Matched all result files'
