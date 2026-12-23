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
python -Bu src/mechanism.py lazy
"$ref/.venv-alignn/bin/python" -Bu src/probe_attr.py lazy
"$gp" -Bu src/fit.py cpu
"$gp" -Bu src/check2.py
bash src/start.sh
python -Bu src/verify.py
python -Bu src/timing.py
python -Bu src/speedproof.py
python3 -B src/report.py
python -Bu src/recap.py
python -Bu src/b2_note.py
python -Bu src/effects.py
python -Bu src/summarize.py
python -B src/explorer.py
node src/check_explorer.js
if test -f raw/timeout.json; then python3 -B src/review.py; fi
python3 -B src/freeze.py
