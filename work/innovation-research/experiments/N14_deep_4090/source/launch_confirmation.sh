#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/../../../../.." && pwd)
r="$root/slices-inverse-generation"
e="$root/work/innovation-research/experiments/N14_deep_4090"
while [[ $(wc -l < "$e/logs/strong_baselines.log") -lt 440 || $(wc -l < "$e/logs/mechanisms.log") -lt 300 ]]; do sleep 4; done
source "$r/.rebuild_local/activate-cpu.sh"
export MPLCONFIGDIR="$e/environment/matplotlib"
python -B "$e/source/lock_external.py" "$e" > "$e/logs/external_lock.log"
mapfile -t arms < <(python -B -c 'import json,sys; print(*json.load(open(sys.argv[1]))["arms"],sep="\n")' "$e/confirmation/execution_lock.json")
/usr/bin/time -o "$e/logs/external_window.time" -f '%e,%U,%S,%x' python -B "$e/source/dispatch.py" "$e" confirmation/p96 "$e/confirmation/D_confirm.local.json" "${arms[@]}" --cores 0,2,4,6,8,10,12,14,16,17,18,19 > "$e/logs/external_execution.log" 2>&1
