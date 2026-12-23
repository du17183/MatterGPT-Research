#!/bin/bash
source "$(dirname "$0")/base.sh"
cd "$W"
export W44_KERNEL=strict
PY="$W/../innovation2-b3-baselines-wave44/env/E1/bin/python"
test -f raw/L/done.json && test -f raw/R/done.json || exit 1
sha256sum -c config/secondary.sha256
for task in fg47 budget47; do
  taskset -c 2,4,6,12 "$PY" -Bu "src/$task.py" L >"raw/$task-L.log" 2>&1 & l=$!
  taskset -c 0,8,10,14 "$PY" -Bu "src/$task.py" R >"raw/$task-R.log" 2>&1 & r=$!
  a=0;b=0;wait "$l" || a=$?;wait "$r" || b=$?
  echo "$task status $a $b"
  test "$a" -eq 0 && test "$b" -eq 0 || exit 1
done
