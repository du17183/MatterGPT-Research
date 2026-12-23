#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
orig=$PWD
sha256sum --quiet -c SHA256SUMS
tmp=$(mktemp -d)
echo "Replay in $tmp"
cp -r config src "$tmp"/
cd "$tmp"
mkdir raw results
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' PYTHONDONTWRITEBYTECODE=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH="$tmp/src" MPLCONFIGDIR="$tmp/mpl"
cp "$orig"/raw/{records*.jsonl,match*.csv,gap_M.csv,q01*.csv} raw/
sha256sum --quiet -c config/design.sha256
if [[ "$#" -eq 1 && "$1" == "--refit" ]];then
  python src/featurize.py M J X
else
  cp "$orig"/raw/{roster_*.csv,pairs_*.csv,features_*.npz} raw/
fi
sed 's|  src/extension.py$|  config/extension_initial.py|' config/learn.sha256|sha256sum --quiet -c -
sha256sum --quiet -c config/parser_update.sha256
sha256sum --quiet -c config/check_update.sha256
test ! -e raw/gap_X.csv && test ! -e raw/gap_J.csv
for pair in MM MJ MX JJ XX;do
  if [[ "$pair" == JJ ]];then
    sed 's|  src/score.py$|  config/score_initial.py|' config/sealed_J.sha256|sha256sum --quiet -c -
    sha256sum --quiet -c config/sealed_X.sha256
    echo 'Locked transfer outputs verified'
    cp "$orig"/raw/{gap_J,gap_X}.csv raw/
  fi
  if [[ "$#" -eq 1 && "$1" == "--refit" ]];then
    python src/learn.py "$pair"
  else
    cp "$orig/results/blind_$pair.npz" "$orig/results/train_$pair.csv" results/
  fi
done
python - <<'PY'
from support import *
for d in "MJX":
 for lab in [False,True]:bounds(d,lab)
PY
python src/score.py MM MJ MX JJ XX
python src/action_audit.py
python src/margins.py
python src/crosscheck.py
for x in "$orig"/results/*;do
 n=$(basename "$x")
 if [[ "$n" != input_exceptions.csv ]];then cmp "$x" "results/$n";fi
done
echo 'Verified stored predictions, support bounds, scores, intervals, historical margins and 24 propagation checks.'
