#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export MPLCONFIGDIR="$PWD/raw/mpl"
for f in verify speedproof c2check independent report; do python -Bu "src/$f.py" |tee "logs/$f.log"; done
