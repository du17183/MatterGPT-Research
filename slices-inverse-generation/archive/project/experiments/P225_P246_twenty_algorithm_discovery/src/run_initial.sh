#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash src/runtime.sh prepare src/campaign.py prepare
P159S_THREADS=5 bash src/runtime.sh train src/campaign.py train
P159S_THREADS=5 bash src/runtime.sh generate src/campaign.py generate B0 B1 B3 B4 I12 I13
bash src/runtime.sh combine src/campaign.py combine
