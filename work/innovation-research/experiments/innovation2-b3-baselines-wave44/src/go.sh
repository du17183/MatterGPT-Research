#!/bin/bash
source "$(dirname "$0")/base.sh"
E="$1";shift
export LAUNCH=$(python3 -c 'import time;print(time.perf_counter())')
exec taskset -c 2,4,6,12 "$W/env/$E/bin/python" -Bu "$W/src/compare44.py" "$@"
