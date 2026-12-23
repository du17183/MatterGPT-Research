#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for i in $(seq 1 1200); do
  if [[ -s manifests/gpu_lease_receipt.json ]]; then break; fi
  sleep 4
done
python3 - <<'PY'
import json
s=json.load(open("manifests/gpu_lease_receipt.json"))
assert s["status"]==0 and s["no_own_context"]
PY
bash src/runtime.sh cpu_validation_trained src/validation141.py &
v=$!
bash src/evaluate.sh gpu_discovery
bash src/runtime.sh stats_gpu_pilot src/stats141.py
wait "$v"
