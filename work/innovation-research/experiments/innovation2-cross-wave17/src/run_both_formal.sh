#!/usr/bin/env bash
set -euo pipefail
experiment=$(cd -- "$(dirname -- "$0")/.." && pwd)
python3 -B "$experiment/src/audit.py" dev
python3 - "$experiment/raw/audit-dev.json" <<'PY'
import json
import sys
with open(sys.argv[1]) as f:
    result=json.load(f)
for key in ('gate','development_ablation'):
    if result.get(key,{}).get('pass_development') is not True:
        sys.exit(f'Formal stage is blocked by {key}')
PY
for group in a b c d e f; do
    case "$group" in
        a) order=(fixed six fused blend);;
        b) order=(six blend fixed fused);;
        c) order=(fused fixed blend six);;
        d) order=(blend fused six fixed);;
        e) order=(fixed blend fused six);;
        f) order=(fused six fixed blend);;
    esac
    for arm in "${order[@]}"; do
        bash "$experiment/src/run_live.sh" "formal-$group" "$arm"
    done
done
python3 -B "$experiment/src/audit.py" formal fused
python3 -B "$experiment/src/audit.py" formal blend
