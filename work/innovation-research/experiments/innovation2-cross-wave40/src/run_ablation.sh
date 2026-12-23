#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
tag="${1:-live}"
test -s "$root/raw/cpu-kv-validation.json"
python3 - "$root/raw/cpu-kv-validation.json" <<'PY'
from pathlib import Path
import json
import sys
assert json.loads(Path(sys.argv[1]).read_bytes())['passed']
PY
exec 9>"$root/raw/.gpu-run.lock"
flock -n 9
gpu_idle_for_research() {
    local active
    active=$(nvidia-smi --query-compute-apps=process_name --format=csv,noheader,nounits) || return 1
    [[ -z "$(awk 'NF && $0 !~ /^[[:space:]]*\/opt\/uuyc\/bin\/uuyc_server[[:space:]]*$/' <<< "$active")" ]]
}
while read -r block seed arm; do
    while ! gpu_idle_for_research; do
        echo "waiting for another GPU compute process before $block $seed $arm"
        sleep 5
    done
    bash "$root/src/run_live.sh" "$block" "$arm" "$seed" "$tag"
done < "$root/config/schedule.tsv"
