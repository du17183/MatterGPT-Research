#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tag=$1
only_alignn=${2:-no}
end=$((SECONDS+1800))
while [[ ! -s "data/$tag/evaluation/work/geometry_receipt.json" ]]; do
  (( SECONDS < end )) || exit 124
  sleep 5
done
if [[ "$only_alignn" == yes ]]; then
  bash src/runtime.sh "alignn_$tag" src/evaluation.py alignn "$tag"
  if [[ "$tag" == p196_val ]]; then
    bash src/runtime.sh checkpoint_choice src/analyze.py select
  else
    bash src/runtime.sh "slopes_$tag" src/analyze.py slopes "$tag"
  fi
else
  bash src/runtime.sh "alignn_$tag" src/evaluation.py alignn "$tag" &
  ap=$!
  bash src/runtime.sh "p0_$tag" src/evaluation.py p0 "$tag" &
  ep=$!
  wait "$ap"
  wait "$ep"
  bash src/runtime.sh "metrics_$tag" src/evaluation.py metrics "$tag"
fi
