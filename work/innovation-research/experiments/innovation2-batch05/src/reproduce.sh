#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ ! -e raw/features.json ]] || { echo 'Use a fresh sibling clone for replay.'; exit 2; }
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
gp="$ref/.venv-gpu/bin/python"
mkdir -p raw logs history
export MPLCONFIGDIR="$PWD/raw/mpl"
cp ../innovation2-batch04/raw/{frozen.pt,features.json,reliability.json} raw/
sha256sum -c --quiet config/pre.sha256
python -Bu src/fit.py cpu |tee logs/cpu.log
unset NVIDIA_VISIBLE_DEVICES CUDA_VISIBLE_DEVICES
"$gp" -Bu src/fit.py cuda |tee logs/fit.log
for k in 0 1; do "$gp" -Bu src/screen.py "$k" |tee "logs/screen$k.log"; done
cp config/selected.json logs/expected.json
python -Bu src/plan.py |tee logs/plan.log
cmp logs/expected.json config/selected.json
# CUDA training may differ at the byte level. Check all original input files and save replay digests separately.
cp config/run.sha256 logs/original.sha256
grep -v '  raw/.*\.pt$' logs/original.sha256 |sha256sum --quiet -c -
sed '/  raw\/.*\.pt$/d' logs/original.sha256 >config/run.sha256
sha256sum raw/*.pt >>config/run.sha256
bash src/series.sh |tee logs/series.log
bash src/rescore.sh

