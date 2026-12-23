#!/usr/bin/env bash
set -euo pipefail
experiment=$(cd -- "$(dirname -- "$0")/.." && pwd)
python3 -B "$experiment/src/audit.py" dev
python3 - "$experiment/raw/audit-dev.json" <<'PY'
import json
import sys
with open(sys.argv[1]) as f:
    result=json.load(f)
if result.get('gate',{}).get('pass_development') is not True:
    sys.exit('Formal stage closed by the development gate')
PY
for group in a b c d e f; do
    case "$group" in
        a) order=(fixed six prompt-fit);;
        b) order=(six prompt-fit fixed);;
        c) order=(prompt-fit fixed six);;
        d) order=(fixed prompt-fit six);;
        e) order=(six fixed prompt-fit);;
        f) order=(prompt-fit six fixed);;
    esac
    for arm in "${order[@]}"; do
        bash "$experiment/src/run_live.sh" "formal-$group" "$arm"
    done
done
python3 -B "$experiment/src/audit.py" formal
