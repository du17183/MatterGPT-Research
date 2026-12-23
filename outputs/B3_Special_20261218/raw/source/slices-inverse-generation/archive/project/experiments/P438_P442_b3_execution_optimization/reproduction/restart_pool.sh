#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
for ((i=0;i<180;i++)); do
  test ! -f raw/P439/receipts.csv || break
  sleep 1
done
test -s raw/P439/receipts.csv
cp manifests/resources.json manifests/resources_initial.json
touch runtime/stop_workers
for ((i=0;i<30;i++)); do
  test ! -f runtime/workers/released.json || break
  sleep 1
done
test -s runtime/workers/released.json
mv runtime/workers runtime/workers_initial
rm runtime/stop_workers
exec bash reproduction/env.sh src/pool438.py
