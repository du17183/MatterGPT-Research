#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
t0=$SECONDS
until [[ -e manifests/e2e_process_exit.txt ]]; do
  (( SECONDS-t0 < 6600 )) || exit 3
  sleep 3
done
[[ -f manifests/s4_done.json ]] || exit 4
[[ ! -e STOP_GPU ]] || exit 5
bash src/lease.sh 1 S4 benchmark_support_cache src/cache_sensitivity.py
