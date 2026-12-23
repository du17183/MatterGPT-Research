#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
scope=$1
[[ $scope == validation || $scope == discovery ]]
test -s "data/$scope/generation_receipt.json"
for evaluator in geometry p0 alignn metrics; do
    bash src/runtime.sh "${evaluator}_$scope" src/eval_pilot.py "$evaluator" "$scope"
done
bash src/runtime.sh "statistics_$scope" src/analyze_pilot.py "$scope"
