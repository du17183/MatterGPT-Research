#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/inputs.sha256
python -B src/policy_audit.py
python -B src/audit.py --full
python -B src/crosscheck.py
python -B src/effects49.py
python -B src/hindsight.py
python -B src/sensitivity.py
python -B src/report49.py
python -B src/to_report.py
python -B src/overview49.py
find raw -type l -printf '%p\t%l\n' |LC_ALL=C sort >report/references.tsv
python -B src/verify49.py
