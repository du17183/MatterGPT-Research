#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c manifests/s5_split_host_recovery.sha256
t0=$SECONDS
until [[ -s manifests/cpu_quality_delivery.json && -s manifests/benchmark_support_cache_receipt_gpu.json ]]; do
  (( SECONDS-t0 < 6600 )) || exit 3
  [[ ! -e STOP_GPU ]] || exit 4
  sleep 3
done
[[ $(cat manifests/e2e_process_exit.txt) == 1 ]]
[[ ! -e STOP_GPU ]]
ssh -o BatchMode=yes -o ConnectTimeout=10 compute-2 'test "$(hostname -s)" = compute-2'
rc=0
bash src/lease.sh 1 S5 benchmark_end_to_end_split src/run.py e2e_split_host || rc=$?
printf '%s\n' "$rc" > manifests/e2e_split_process_exit.txt
exit "$rc"
