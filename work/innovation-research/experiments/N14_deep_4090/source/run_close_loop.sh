#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/../../../../.." && pwd)
r="$root/slices-inverse-generation"
e="$root/work/innovation-research/experiments/N14_deep_4090"
source "$r/.rebuild_local/activate-cpu.sh"
export MPLCONFIGDIR="$e/environment/matplotlib"
export PYTHONPATH="$r/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/src"
exec python -B "$e/source/close_loop.py" "$e" "$@"
