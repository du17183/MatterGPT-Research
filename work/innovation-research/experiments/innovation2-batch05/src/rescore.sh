#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export MPLCONFIGDIR="$PWD/raw/mpl"
python -Bu src/verify.py |tee logs/verify.log
python -Bu src/speedproof.py |tee logs/speedproof.log
python -Bu src/c2check.py |tee logs/c2.log
python -Bu src/independent.py |tee logs/independent.log
python -Bu src/mechanism_tests.py |tee logs/mechanism.log
python -Bu src/report5.py

