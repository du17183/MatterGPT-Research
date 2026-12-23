#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/inputs.sha256
python -B src/history.py
python -B src/audit.py --full
python -B src/crosscheck.py
python -B src/analysis48.py
python -B src/bounds.py
python -B src/report48.py
python -B src/explore.py
python -B src/robustness.py
