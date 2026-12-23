#!/bin/bash
source "$(dirname "$0")/base.sh"
cd "$W"
export W44_KERNEL=strict
export LAUNCH=$(python3 -c 'import time; print(time.perf_counter())')
PY="$W/../innovation2-b3-baselines-wave44/env/E1/bin/python"
taskset -c 2,4,6,12 "$PY" -Bu src/driver47.py L >raw/L.log 2>&1 &
left=$!
taskset -c 0,8,10,14 "$PY" -Bu src/driver47.py R >raw/R.log 2>&1 &
right=$!
a=0;b=0
wait "$left" || a=$?
wait "$right" || b=$?
echo "exit codes $a and $b"
test "$a" -eq 0 && test "$b" -eq 0
