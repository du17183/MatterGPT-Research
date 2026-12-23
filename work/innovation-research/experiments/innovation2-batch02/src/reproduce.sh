#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exp="$PWD"
ref="$(cd "$exp/../../../.." && pwd)/slices-inverse-generation"
gp="$ref/.venv-gpu/bin/python"
source "$ref/.rebuild_local/activate-cpu.sh"
[[ ! -f raw/features.json ]] || { echo 'Use a fresh clone and keep these measured data.'; exit 2; }
mkdir -p raw logs history
python3 -B src/history.py
python3 -B src/extend.py
python3 -B src/index_history.py
# use protocol-locked rosters, avoid recomputing exclusions from future experiments
python -B src/capacity.py
"$gp" -Bu src/data.py
"$gp" -Bu src/fit.py cpu
"$gp" -Bu src/check2.py
timeout 180 "$gp" -Bu src/fit.py cuda
"$gp" -Bu src/extra_checks.py
for a in fixed six; do timeout 180 bash src/baseline.sh dev-a "$a" 0; done
timeout 240 taskset -c 16 "$gp" -Bu src/screen.py
for a in mle I11 I12; do timeout 180 bash src/baseline.sh dev-a "$a" 0; done
python3 -Bu src/series.py
python -Bu src/verify.py
python -Bu src/timing.py
python -Bu src/speedproof.py
python3 -B src/report.py
python -Bu src/recap.py
python -Bu src/b2_note.py
python3 -B src/freeze.py
