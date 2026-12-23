#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/../../../../.." && pwd)
r="$root/slices-inverse-generation"
e="$root/work/innovation-research/experiments/N14_deep_4090"
while ! test -s "$e/confirmation/Proxy_Paired_Deltas.csv"; do sleep 4; done
source "$r/.rebuild_local/activate-cpu.sh"
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$e/environment/matplotlib"
python -B "$e/source/aggregate.py" "$e"
python -B "$e/source/report_development.py" "$e"
python -B "$e/source/report_final.py" "$e"
python -B "$e/source/verify_deliverables.py" "$e"
sha256sum -c "$e/environment/prior_seal.sha256" --quiet
sha256sum -c "$root/work/innovation-research/experiments/innovation_discovery_4090/environment/frozen_c2_b3_r2.sha256" --quiet
git -C "$r" diff --quiet
git -C "$r" diff --cached --quiet
python -B "$e/source/seal.py" "$e" "$root/outputs/N14_deep_4090.tar.gz"
