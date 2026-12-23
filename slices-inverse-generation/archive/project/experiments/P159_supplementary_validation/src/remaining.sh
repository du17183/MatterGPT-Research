#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/.."
for ((i=0;i<900;i++)); do
 test -e manifests/train_fields_receipt_gpu.json && break
 sleep 2
done
test -s manifests/train_fields_receipt_gpu.json || exit 3
sleep 2
test -s manifests/s0_compatibility.json || exit 4
test -s manifests/fresh_screen_receipt.json || exit 5
rc4=0
bash src/lease.sh 1 S4 benchmark_h20 src/run.py perf || rc4=$?
rct=0
bash src/lease.sh 1 S4 microprofile_train src/gpu_probe.py || rct=$?
rc6=0
bash src/lease.sh 1 S6 generate_screen src/run.py quality || rc6=$?
rcd=0
bash src/lease.sh 1 S6 generate_dev src/run.py quality_quick || rcd=$?
printf '{"quality_exit":%s,"dev_exit":%s,"benchmark_exit":%s,"microprofile_exit":%s}\n' "$rc6" "$rcd" "$rc4" "$rct" > manifests/screen_generation_closed.json
rc5=0
bash src/lease.sh 1 S5 benchmark_end_to_end src/run.py e2e || rc5=$?
printf '%s\n' "$rc5" > manifests/e2e_process_exit.txt
