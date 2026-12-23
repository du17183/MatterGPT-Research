set -euo pipefail
source <(sed '/^if \[ ! -f config\/roster/,$d' src/crystal.sh)
taskset -c 2 "$PY" -Bu src/history_color.py
