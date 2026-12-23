#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for i in $(seq 1 45); do
  if [[ -s P256_i13_failure_attribution/attribution_receipt.json ]]; then break; fi
  sleep 1
done
test -s P256_i13_failure_attribution/attribution_receipt.json
bash src/runtime.sh apcl_train src/apcl.py train
bash src/runtime.sh apcl_generate src/apcl.py generate
for phase in geometry p0 alignn metrics; do
  bash src/runtime.sh "${phase}_apcl" src/eval260.py apcl "$phase"
done
