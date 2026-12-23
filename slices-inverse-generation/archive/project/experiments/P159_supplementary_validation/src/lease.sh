#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
idx=$1
stage=$2
shift 2
job=$1
shift
exec 9>logs/gpu_lease.lock
flock -n 9
sha256sum -c manifests/prereg.sha256
test -s manifests/historical_audit.json
bash src/runtime.sh "idle_$job" src/resources.py start "$idx" "$job" "$stage"
lease="manifests/${job}_lease.json"
export P159S_GPU_LEASE_UUID=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["uuid"])' "$lease")
export P159S_SCOPE_TIMEOUT_S=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["wall_s"])' "$lease")
rc=0
bash src/runtime.sh "gpu_$job" "$@" "$lease" || rc=$?
bash src/runtime.sh "release_$job" src/resources.py end "$job" "$rc"
exit "$rc"
