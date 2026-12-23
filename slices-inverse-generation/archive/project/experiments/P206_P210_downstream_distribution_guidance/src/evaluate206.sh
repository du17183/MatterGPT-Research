#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tag=$1
g=${2:-24}
end=$((SECONDS+1500))
while [[ ! -s "data/$tag/generation_receipt.json" ]]; do
  (( SECONDS < end )) || exit 124
  sleep 4
done
bash src/runtime.sh "reconstruct_$tag" src/eval206.py geometry "$tag" --workers "$g"
bash src/runtime.sh "p0_$tag" src/eval206.py p0 "$tag" &
ep=$!
bash src/runtime.sh "alignn_$tag" src/eval206.py alignn "$tag" &
ap=$!
wait "$ep"
wait "$ap"
bash src/runtime.sh "metrics_$tag" src/eval206.py metrics "$tag"
