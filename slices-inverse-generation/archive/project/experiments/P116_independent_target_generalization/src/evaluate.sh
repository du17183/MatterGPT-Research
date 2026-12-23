#!/usr/bin/env bash
set -e -o pipefail
cd "$(dirname "$0")/.."
source src/runtime.sh
stage="$1"
"$PY116" -B -u src/eval116.py p96 "$stage" > "logs/${stage}_p96.log" 2>&1
"$PY116" -B -u src/eval116.py p0 "$stage" > "logs/${stage}_p0.log" 2>&1 &
a=$!
"$ALIGNN_PY" -B -u src/eval116.py alignn "$stage" > "logs/${stage}_alignn.log" 2>&1 &
b=$!
status=0
wait "$a" || status=1
wait "$b" || status=1
test "$status" = 0
"$PY116" -B -u src/eval116.py metrics "$stage" > "logs/${stage}_metrics.log" 2>&1
