#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for attempt in $(seq 1 100); do
    if [[ $(find data/model_pilot -maxdepth 1 -name '*_receipt.json' | wc -l) -eq 16 ]]; then break; fi
    sleep 4
done
bash src/run_model.sh pilot_assemble src/pilot_evaluation.py assemble
bash src/run_model.sh pilot_reconstruct src/pilot_evaluation.py reconstruct
bash src/run_model.sh p0_pilot src/pilot_evaluation.py p0 &
p0=$!
bash src/run_model.sh alignn_pilot src/pilot_evaluation.py alignn &
alignn=$!
status=0
wait "$p0" || status=1
wait "$alignn" || status=1
[[ "$status" -eq 0 ]]
bash src/run_model.sh pilot_metrics src/pilot_evaluation.py metrics
bash src/run_model.sh pilot_analyze src/pilot_evaluation.py analyze
