#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export MPLCONFIGDIR="$PWD/raw/mpl"
for mode in "$@"; do
 for s in geom p0 alignn; do
  py="$(command -v python)"
  if [[ "$s" == alignn ]]; then py="$ref/.venv-alignn/bin/python"; fi
  timeout -k 3 80 taskset -c 8 "$py" -Bu src/profile_cpu.py "$s" "$mode" >>"logs/prof-$mode.log" 2>&1
 done
done
