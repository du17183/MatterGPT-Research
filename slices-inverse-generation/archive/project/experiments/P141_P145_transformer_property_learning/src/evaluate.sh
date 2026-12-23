#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
stage=$1
bash src/runtime.sh "assemble_$stage" src/eval141.py "$stage" assemble
bash src/runtime.sh "reconstruct_$stage" src/eval141.py "$stage" reconstruct
bash src/runtime.sh "p0_$stage" src/eval141.py "$stage" p0 &
p0=$!
bash src/runtime.sh "alignn_$stage" src/eval141.py "$stage" alignn &
alignn=$!
result=0
wait "$p0" || result=1
wait "$alignn" || result=1
[[ "$result" == 0 ]]
bash src/runtime.sh "metrics_$stage" src/eval141.py "$stage" metrics
