#!/usr/bin/env bash
set -euo pipefail
base=$(cd -- "$(dirname -- "$0")" && pwd)
cd "$base"
sha256sum --quiet -c SHA256SUMS
tmp=$(mktemp -d)
echo "Isolated replay in $tmp"
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$tmp/mpl"
mkdir "$tmp"/{raw,results}
cp -a config src "$tmp/"
cd "$tmp"
cp "$base"/raw/{dev*,confirm*,reference*,test.csv,test.npy} raw/
python -B src/bound.py
if [ "$#" = 1 ] && [ "$1" = "--refit" ];then
  python -B src/refit.py "$base"
fi
cp "$base"/raw/{oof_*,folds_*,test_matrix.npz} raw/
python -B src/model.py
python -B src/commit.py blind
test ! -f raw/test_labels.csv
sha256sum --quiet -c config/sealed.sha256
echo 'All fixed-score predictions, triples and model weights verified before copying test responses'
cp "$base"/raw/test_labels.csv raw/
python -B src/score.py dev confirm test
python -B src/audit.py
python -B src/ties.py
for file in "$base"/results/*;do
  if [ "$(basename "$file")" != "cost.csv" ];then cmp "$file" "results/$(basename "$file")";fi
done
echo "All non-timing results match"
