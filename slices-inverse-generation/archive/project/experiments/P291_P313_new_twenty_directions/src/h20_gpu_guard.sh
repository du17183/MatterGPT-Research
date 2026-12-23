#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mode=$1
script=$2
uuid=GPU-REDACTED
[ "$(hostname -s)" = compute-2 ]
check() {
  date -Iseconds
  nvidia-smi --query-gpu=index,uuid,name,memory.total,memory.used,utilization.gpu --format=csv
  nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory --format=csv
}
check > "logs/${mode}_preflight.txt"
mem=$(nvidia-smi -i "$uuid" --query-gpu=memory.used --format=csv,noheader,nounits)
util=$(nvidia-smi -i "$uuid" --query-gpu=utilization.gpu --format=csv,noheader,nounits)
active=$(nvidia-smi -i "$uuid" --query-compute-apps=pid --format=csv,noheader,nounits)
if [[ -n "$active" || "$mem" -gt 20 || "$util" -ne 0 ]]; then
  echo "STOP card occupied: memory=$mem utilization=$util pids=$active"
  exit 8
fi
sha256sum -c --quiet manifests/initial.sha256
start=$(date +%s.%N)
export P291_DEVICE="$uuid" P159S_SCOPE_TIMEOUT_S=1400
src/runtime.sh "$mode" "$script" &
runner=$!
(
  while kill -0 "$runner" 2>/dev/null; do
    printf '%s ' "$(date -Iseconds)"
    pids=$(nvidia-smi -i "$uuid" --query-compute-apps=pid,used_memory --format=csv,noheader,nounits) || {
      kill -TERM "$runner" 2>/dev/null || true
      break
    }
    printf '%s\n' "$pids"
    while IFS=, read -r pid used; do
      [[ "$pid" =~ ^[0-9]+$ ]] || continue
      if [[ -r /proc/$pid/cmdline ]] && ! tr '\0' ' ' < "/proc/$pid/cmdline" | grep -Fq -- "$script"; then
        echo "STOP concurrent PID $pid; terminate only own timeout process"
        # timeout forwards TERM to its own child
        children=$(pgrep -P "$runner" -x timeout || true)
        if [[ -n "$children" ]]; then kill -TERM "$children" 2>/dev/null || true; fi
        kill -TERM "$runner" 2>/dev/null || true
        exit 7
      fi
    done <<< "$pids"
    sleep 2
  done
) > "logs/${mode}_exclusive_sample.txt" 2>&1 &
monitor=$!
code=0
wait "$runner" || code=$?
kill -TERM "$monitor" 2>/dev/null || true
end=$(date +%s.%N)
check > "logs/${mode}_postflight.txt"
awk -v start="$start" -v end="$end" -v code="$code" 'BEGIN {printf "launch_to_exit_upper_s=%.4f\ngpu_h_upper=%.7f\nexit=%d\n",end-start,(end-start)/3600,code}' > "logs/${mode}_ledger.txt"
exit "$code"
