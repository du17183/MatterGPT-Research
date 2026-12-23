#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for i in $(seq 1 160); do
    if [[ -s data/apcl/discovery/metric_receipt.json ]]; then break; fi
    sleep 5
done
test -s data/apcl/discovery/metric_receipt.json
bash src/runtime.sh statistics_apcl src/endpoints.py apcl
if ! python3 -c 'import json,sys;sys.exit(json.load(open("P258_apcl_training_generation/P258_gate.json"))["go"])'; then exit 0; fi
test -s P259_best_of_k_teacher_distillation/teacher_data_gate.json
if ! python3 -c 'import json,sys;sys.exit(not json.load(open("P259_best_of_k_teacher_distillation/teacher_data_gate.json"))["go"])'; then exit 0; fi
bash src/runtime.sh teacher_train src/teacher.py train
bash src/runtime.sh teacher_generate src/teacher.py generate
for phase in geometry p0 alignn metrics; do
  bash src/runtime.sh "${phase}_teacher" src/eval260.py teacher "$phase"
done
bash src/runtime.sh statistics_teacher src/endpoints.py teacher
