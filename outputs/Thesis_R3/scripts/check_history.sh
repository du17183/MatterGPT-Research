set -e
source scripts/env.sh
unset PYTHONPATH
"$PY" -B "$T/src/verify.py"
for n in "$D" "$R/outputs/B3_Rescue_20261222"; do (cd "$n"; bash src/offline.sh); done
mkdir -p tmp/recheck
cp -r "$B"/{raw,src,results,B3*.csv,config} tmp/recheck/
bash tmp/recheck/src/offline.sh
