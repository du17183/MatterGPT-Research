#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
stage=$1
if [[ ! -e "data/$stage/generated.json" ]]; then bash src/runtime.sh "assemble_$stage" src/eval158.py "$stage" assemble; fi
bash src/runtime.sh "reconstruct_$stage" src/eval158.py "$stage" reconstruct
bash src/runtime.sh "p0_$stage" src/eval158.py "$stage" p0 &
a=$!
bash src/runtime.sh "alignn_$stage" src/eval158.py "$stage" alignn &
b=$!
bad=0
wait "$a" || bad=1
wait "$b" || bad=1
test "$bad" = 0
bash src/runtime.sh "metrics_$stage" src/eval158.py "$stage" metrics
