#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
scope=$1
workers=$2
[[ $scope == validation || $scope == discovery ]]
[[ $workers =~ ^[0-9]+$ && $workers -gt 0 && $workers -le 24 ]]
receipt="data/$scope/generation_receipt.json"
lease="logs/gpu_$scope.lease.log"
deadline=$((SECONDS+3600))
while [[ ! -s $receipt ]] || ! grep -q '^hold_end=' "$lease"; do
    if [[ -s $lease ]] && grep -q '^hold_end=' "$lease" && [[ ! -s $receipt ]]; then
        exit 20
    fi
    (( SECONDS < deadline )) || exit 124
    sleep 3
done
bash src/runtime.sh "reconstruct_$scope" src/eval_pilot.py geometry "$scope" --workers "$workers"
bash src/runtime.sh "p0_$scope" src/eval_pilot.py p0 "$scope" &
p0=$!
bash src/runtime.sh "alignn_$scope" src/eval_pilot.py alignn "$scope" &
alignn=$!
p0_status=0
alignn_status=0
wait "$p0" || p0_status=$?
wait "$alignn" || alignn_status=$?
(( p0_status==0 && alignn_status==0 ))
bash src/runtime.sh "metrics_$scope" src/eval_pilot.py metrics "$scope"
bash src/runtime.sh "statistics_$scope" src/analyze_pilot.py "$scope"
