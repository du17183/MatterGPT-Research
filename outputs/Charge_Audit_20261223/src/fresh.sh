#!/usr/bin/env bash
# Run only in a fresh sibling copy made as described in the reproduction notes.
set -euo pipefail
source env.sh
test ! -e results/capture_dev.csv || { echo "Refusing to overwrite an existing analysis."; exit 2; }
(cd "$R";sha256sum --quiet -c "$Z/config/assets.sha256")
bash src/integrity.sh
bash src/make.sh
"$PY" src/history.py
taskset -c 4 "$PY" src/capture.py dev
"$PY" src/ceiling.py
sha256sum --quiet -c config/input.lock
sha256sum --quiet -c config/gen.lock
taskset -c 4 "$PY" src/capture.py hold
taskset -c 7 "$PY" src/capture.py gen
bash src/run.sh dev 1
bash src/run.sh hold 3
bash src/run.sh gen 1
for st in validate project match stats bounds;do "$PY" src/$st.py;done
bash src/integrity.sh

