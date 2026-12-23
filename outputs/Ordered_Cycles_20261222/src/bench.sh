set -euo pipefail
source env.sh
sha256sum --quiet -c config/timing.lock
cores=(2 4 6 12)
pids=()
for i in 0 1 2 3; do
 taskset -c "${cores[i]}" "$PY" -Bu src/run.py "$i" >"logs/run$i.log" 2>&1 &
 pids+=("$!")
done
for p in "${pids[@]}";do wait "$p";done

