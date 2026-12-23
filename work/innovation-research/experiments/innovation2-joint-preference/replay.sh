#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
srcdir="$PWD"
sha256sum --quiet -c SHA256SUMS
scratch=$(mktemp -d)
echo "New replay $scratch"
cp -r src config raw "$scratch/"
cd "$scratch"
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' PYTHONDONTWRITEBYTECODE=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH="$scratch/src" MPLCONFIGDIR="$scratch/mpl"
mkdir results
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/fit.sha256
python src/audit.py
if [[ "$#" -eq 1 && "$1" == "--refit" ]];then
 python src/inputs.py
 sha256sum --quiet -c config/fit.sha256
 python -u src/learn.py
else
 cp "$srcdir"/results/{predictions.npz,splits.json} results/
fi
python src/choose.py
sha256sum --quiet -c config/locked.sha256
python src/evaluate.py
python src/check.py
sha256sum --quiet -c config/diagnosis.sha256
if [[ "$#" -eq 1 && "$1" == "--refit" ]];then
 python src/placebo.py
else
 cp "$srcdir"/results/placebo.* results/
fi
for f in "$srcdir"/results/*;do
 cmp "$f" "results/$(basename "$f")"
done
echo 'PASS: decisions, bootstrap, signal checks and end points match.'
