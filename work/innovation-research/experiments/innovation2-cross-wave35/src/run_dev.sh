#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
tag="${1:-live}"
for spec in 'a fixed six bridge' 'b six bridge fixed' 'c bridge fixed six'; do
    read -r group first second third <<< "$spec"
    for arm in "$first" "$second" "$third"; do
        bash "$root/src/run_live.sh" "dev-$group" "$arm" "$tag"
    done
done
python3 -B "$root/src/audit_live.py" dev bridge "$tag"
