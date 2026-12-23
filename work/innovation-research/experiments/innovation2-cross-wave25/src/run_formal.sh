#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
python3 -B "$root/src/audit.py" dev
python3 - "$root/raw/audit-dev.json" <<'PY'
import json,sys
with open(sys.argv[1]) as f:
    assert json.load(f)['gate'].get('pass_development') is True
PY
for group in a b c d e f; do
  case "$group" in
    a) arms=(fixed six joint);;
    b) arms=(six joint fixed);;
    c) arms=(joint fixed six);;
    d) arms=(fixed joint six);;
    e) arms=(six fixed joint);;
    f) arms=(joint six fixed);;
  esac
  for arm in "${arms[@]}"; do bash "$root/src/run_live.sh" "formal-$group" "$arm"; done
done
python3 -B "$root/src/audit.py" formal
