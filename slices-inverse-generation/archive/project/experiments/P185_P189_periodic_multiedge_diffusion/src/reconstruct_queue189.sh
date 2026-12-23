#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
t0=$(date +%s)
while [[ ! -s P189_independent_validation/discovery_receipt.json ]]; do
    if [[ -f logs/discovery.host.log ]] && grep -q '^hold_end=' logs/discovery.host.log; then
        echo 'STOP discovery exited without a completion receipt'; exit 1
    fi
    if [[ -f logs/validation.host.log ]] && grep -q '^hold_end=' logs/validation.host.log && [[ ! -s data/validation_release.sha256 ]]; then
        sleep 3
        [[ -s data/validation_release.sha256 ]] || { echo 'STOP validation did not seal'; exit 1; }
    fi
    if (( $(date +%s)-t0 > 7200 )); then echo 'STOP discovery did not start in time'; exit 1; fi
    sleep 5
done
bash src/runtime189.sh reconstruct_p189 src/reconstruct189.py
bash src/runtime189.sh analysis_p189 src/analyze189.py
