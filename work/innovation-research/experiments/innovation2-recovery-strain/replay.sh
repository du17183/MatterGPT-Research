#!/usr/bin/env bash
set -euo pipefail
base=$(cd -- "$(dirname -- "$0")" && pwd)
cd "$base"
sha256sum --quiet -c SHA256SUMS
tmp=$(mktemp -d)
echo "Temporary replay in $tmp"
cp -a config src "$tmp/"
cd "$tmp"
mkdir raw results
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$tmp/mpl"
python -B src/verify.py
cp "$base"/raw/W45* raw/
python -B src/screen.py
python -B src/bound.py
cp "$base"/raw/{exclusion.csv,shells.npz,reference.csv,W46_input.json} raw/
test ! -f raw/W46_truth.json
python -B src/test.py predict
cmp results/predictions.json "$base"/results/predictions.json
echo "Blind predictions reproduced without the W46 label file"
cp "$base"/raw/W46_{truth.json,manifest.csv} raw/
python -B src/test.py evaluate stats
python -B src/post.py
python -B src/verify.py audit
for fn in "$base"/results/*;do cmp "$fn" "results/$(basename "$fn")";done
echo 'PASS. All results reproduced.'
