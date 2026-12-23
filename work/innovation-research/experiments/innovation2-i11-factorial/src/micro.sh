#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
source "$(cd ../../../.. && pwd)/slices-inverse-generation/.rebuild_local/activate-cpu.sh"
export MPLCONFIGDIR="$PWD/raw/mpl"
test -f raw/checked-formal-e-2.json
timeout 120 taskset -c 10 python -Bu src/d4_control.py >logs/d4-control.log 2>&1
timeout 160 taskset -c 12 python -Bu src/energy_control.py >logs/energy-control.log 2>&1
