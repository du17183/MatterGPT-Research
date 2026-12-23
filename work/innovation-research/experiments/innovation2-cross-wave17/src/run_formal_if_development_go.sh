#!/usr/bin/env bash
set -euo pipefail
experiment=$(cd -- "$(dirname -- "$0")/.." && pwd)
candidate="${1:-blend}"
[[ "$candidate" == blend || "$candidate" == fused ]]
python3 -B "$experiment/src/audit.py" dev
python3 - "$experiment/raw/audit-dev.json" "$candidate" <<'PY'
import json
import sys
with open(sys.argv[1]) as f:
    result=json.load(f)
key='gate' if sys.argv[2]=='blend' else 'development_ablation'
if result.get(key,{}).get('pass_development') is not True:
    sys.exit('Formal stage closed by the development gate')
PY
for group in a b c d e f; do
    case "$group" in
        a) order=(fixed six "$candidate");;
        b) order=(six "$candidate" fixed);;
        c) order=("$candidate" fixed six);;
        d) order=(fixed "$candidate" six);;
        e) order=(six fixed "$candidate");;
        f) order=("$candidate" six fixed);;
    esac
    for arm in "${order[@]}"; do
        bash "$experiment/src/run_live.sh" "formal-$group" "$arm"
    done
done
python3 -B "$experiment/src/audit.py" formal "$candidate"
