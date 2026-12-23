#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
card=$1
t0=$(date +%s)
for arm in M0 C1 C2_random C3_periodic; do
    while [[ ! -s "data/training/${arm}_18501/receipt.json" ]]; do
        if [[ -f "logs/train_$arm.host.log" ]] && grep -q '^hold_end=' "logs/train_$arm.host.log"; then
            echo "STOP $arm missing training receipt"; exit 1
        fi
        if (( $(date +%s)-t0 > 3600 )); then echo "STOP training wait limit"; exit 1; fi
        sleep 5
    done
done
# The final receipt precedes the Python process returning. Check GPU release in lease.
while ! grep -q '^hold_end=' logs/train_C3_periodic.host.log; do sleep 3; done
sha256sum -c data/metric_and_schedule_addendum.sha256
bash src/lease189.sh "$card" validation 3490 src/sample189.py validation
sha256sum data/schedule_lock.json   P189_independent_validation/P189_Validation_Schedule_Grid.csv   data/panel_manifest.csv > data/validation_release.sha256
bash src/lease189.sh "$card" discovery 3490 src/sample189.py discovery
