# Recalculate all main numbers without reconstruction, torch, external source trees, or weight files.
set -euo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
cd "$SRC"
PY=${PY:-python3}
export PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export P="$SRC/raw/history/P"
for k in {44..47}; do declare -gx W$k=$(echo "$SRC"/raw/history/innovation2-*-wave$k); done
mkdir -p "$SRC/build"
O=$(mktemp -d "$SRC/build/check.XXXXXXXX")
cd "$O";mkdir -p raw/W43 results
ln -s "$SRC/raw/trial" raw/trial
ln -s "$SRC/raw/rss.csv" raw/rss.csv
cp "$SRC/results/quality.csv" results/
export W43_RESULTS="$O/raw/W43"
export PYTHONPATH=$(echo "$SRC"/raw/history/work/innovation-research/experiments/innovation2-*-wave43/src)
"$PY" -c 'from audit_archive import paired, mechanism;paired();mechanism()'
for k in stats components extra budget; do "$PY" "$SRC/src/$k.py" > "$k.log";done
for f in raw/W43/* B3*.csv results/*.csv; do cmp "$f" "$SRC/$f";done
"$PY" "$SRC/src/check.py"
echo "Verified deterministic tables in $O"
