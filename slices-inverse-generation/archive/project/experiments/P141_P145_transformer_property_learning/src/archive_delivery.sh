#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for i in $(seq 1 180); do
  if [[ -s P144_T03_property_preference_optimization/pilot_decision.json && -s P144_T03_property_preference_optimization/Geometry_Length_Summary.csv ]]; then break; fi
  sleep 2
done
bash src/runtime.sh report145 src/report145.py
bash src/runtime.sh deliver_checks src/verify141.py
