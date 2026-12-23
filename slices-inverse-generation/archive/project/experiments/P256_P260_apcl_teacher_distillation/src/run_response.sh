#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for i in $(seq 1 160); do
    if [[ -s data/apcl/discovery/metric_receipt.json ]]; then break; fi
    sleep 5
done
test -s data/apcl/discovery/metric_receipt.json
bash src/runtime.sh response_generate src/condition_generation.py generate
for phase in geometry p0 alignn metrics; do
  bash src/runtime.sh "${phase}_response" src/eval260.py response "$phase"
done
bash src/runtime.sh response_statistics src/condition_generation.py summarize
