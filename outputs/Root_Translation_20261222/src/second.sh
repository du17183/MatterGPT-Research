set -euo pipefail
source <(sed '/^if \[ ! -f config\/roster/,$d' src/assets.sh)
"$PY" src/second.py
sha256sum -c --quiet config/second.lock
cd replication
if [ ! -f config/roster.json ];then taskset -c 4 "$PY" -Bu build/draw2.py; fi
sha256sum config/roster.json >config/roster.lock
GFORTRAN_UNBUFFERED_ALL=y taskset -c 4 "$PY" -Bu build/collect2.py

