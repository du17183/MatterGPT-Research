#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum --check --quiet config/pre.sha256
sha256sum --check --quiet config/run.sha256
while read -r group arm k; do
 if [[ -f raw/live-$group-$k-$arm/runtime.json ]]; then echo "$group $arm $k existing"; continue; fi
 date -Iseconds
 timeout --kill-after=6s 180s bash src/baseline.sh "$group" "$arm" "$k"
done < <(python3 -c "import json,sys;[print(*r) for r in json.load(open(sys.argv[1]))['order']]" "${1:-config/selected.json}")
