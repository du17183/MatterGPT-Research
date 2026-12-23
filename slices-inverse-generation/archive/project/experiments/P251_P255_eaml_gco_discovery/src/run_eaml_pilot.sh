#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash src/runtime.sh eaml_train_fixed src/eaml_pilot.py train
bash src/runtime.sh eaml_generate src/eaml_pilot.py generate
for phase in geometry p0 alignn metrics; do
    bash src/runtime.sh "${phase}_eaml" src/evaluate_eaml.py "$phase"
done
