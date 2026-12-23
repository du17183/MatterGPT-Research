#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
python3 -B "$root/src/audit_live.py" dev
python3 - "$root/raw/audit-dev.json" <<'PY'
import json,sys
with open(sys.argv[1]) as f:
    assert json.load(f)['gate'].get('pass_development') is True
PY
for group in a b c d e f; do
  case "$group" in
    a) arms=(fixed six order);;
    b) arms=(six order fixed);;
    c) arms=(order fixed six);;
    d) arms=(fixed order six);;
    e) arms=(six fixed order);;
    f) arms=(order six fixed);;
  esac
  for arm in "${arms[@]}"; do bash "$root/src/run_live.sh" "formal-$group" "$arm"; done
done
python3 -B "$root/src/audit_live.py" formal
