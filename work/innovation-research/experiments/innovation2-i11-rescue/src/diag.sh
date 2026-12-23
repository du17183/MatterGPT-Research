#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export MPLCONFIGDIR="$PWD/raw/mpl"
timeout -k 2 25 taskset -c 8 python -Bu src/diag.py "$@"
