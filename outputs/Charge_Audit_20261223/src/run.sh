set -euo pipefail
source env.sh
mode=$1
pids=()
for slot in 0 1 2 3;do
 taskset -c $((4+slot*2)) "$PY" src/trial.py "$mode" "$slot" 4 "$2" > logs/"$mode"_$slot.log 2>&1 &
 pids+=($!)
done
for pid in "${pids[@]}";do wait "$pid";done
