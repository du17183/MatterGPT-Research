#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source_dir=$PWD
sha256sum --quiet -c SHA256SUMS
dest=$(mktemp -d)
echo "Isolated replay $dest"
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' PYTHONDONTWRITEBYTECODE=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLCONFIGDIR="$dest/mpl" PYTHONPATH="$dest/src"
cp -r config src "$dest/"
mkdir "$dest"/{raw,results}
cd "$dest"
while read -r sha path;do
  case "$path" in raw/*) cp "$source_dir/$path" "$path" ;; esac
done <config/screen.sha256
sha256sum --quiet -c config/screen.sha256
test ! -e raw/fresh_labels.csv
python src/bound.py
if [[ "$#" -eq 1 && "$1" == --refit ]];then
  python -u src/predict.py
else
  cp "$source_dir"/results/{actions.csv,*npz} results/
fi
python src/checks.py
sha256sum --quiet -c config/sealed.sha256
echo 'Locked forecasts, data inputs, choices and code verified before copying test responses'
cp "$source_dir/raw/fresh_labels.csv" raw/
python src/evaluate.py
python src/diagnosis.py
for f in "$source_dir"/results/*;do
 n=$(basename "$f")
 if [[ "$n" != cost.csv ]];then cmp "$f" "results/$n";fi
done
echo 'All non-timing results match.'
