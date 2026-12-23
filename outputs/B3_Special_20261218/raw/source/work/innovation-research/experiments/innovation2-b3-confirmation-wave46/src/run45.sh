#!/bin/bash
source "$(dirname "$0")/base.sh"
export W44_KERNEL=strict
export LAUNCH=$(python3 -c 'import time; print(time.perf_counter())')
script="$1";shift
exec taskset -c 2,4,6,12 "$W/../innovation2-b3-baselines-wave44/env/E1/bin/python" -Bu "$W/src/$script" "$@"
