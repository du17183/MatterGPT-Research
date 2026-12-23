#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ ! -e raw/features.json ]] || { echo 'Please use a fresh sibling clone.'; exit 2; }
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
gp="$ref/.venv-gpu/bin/python"
mkdir -p raw logs history
export MPLCONFIGDIR="$PWD/raw/mpl"
sha256sum --quiet -c config/archived.sha256
grep -v '  raw/' config/pre.sha256 |sha256sum --quiet -c -
python -Bu src/data.py | tee logs/data.log
python -Bu src/fit.py cpu |tee logs/cpu.log
unset NVIDIA_VISIBLE_DEVICES CUDA_VISIBLE_DEVICES
"$gp" -Bu src/fit.py cuda |tee logs/fit.log
for k in 0 1; do "$gp" -Bu src/screen.py "$k" |tee "logs/screen$k.log"; done
cp config/selected.json logs/expected.json
python -Bu src/plan.py |tee logs/plan.log
cmp logs/expected.json config/selected.json
for f in pre run; do
 cp "config/$f.sha256" "logs/$f.original"
 grep -v '  raw/' "logs/$f.original" |sha256sum --quiet -c -
 grep -v '  raw/' "logs/$f.original" >"config/$f.sha256"
 awk '/  raw\//{print $2}' "logs/$f.original" |xargs sha256sum >>"config/$f.sha256"
done
bash src/series.sh |tee logs/series.log
bash src/rescore.sh
