#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
python -Bu src/verify.py >>logs/verify.log 2>&1
python -Bu src/assess.py >logs/assess.log
python -Bu src/timing.py
python -Bu src/speedproof.py
python -Bu src/report.py
python -Bu src/recap.py
python -Bu src/b2_note.py
python -Bu src/effects.py
python -Bu src/summarize.py
python -B src/explorer.py
node src/check_explorer.js
