#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c manifests/prereg.sha256
sha256sum -c manifests/cpu_quality_scope.sha256
sha256sum -c manifests/cpu_diagnostic_dispatch_addendum.sha256
sha256sum -c manifests/cpu_diagnostic_parallel_receipt.sha256
for marker in gate0_codec frozen_baselines target_validation_receipt history_verification; do
    test -s "manifests/$marker.json"
done
for arm in B2; do
    stage="quality_cpu_$arm"
    test ! -e "data/$stage/$arm"_outputs.json
    start=$(date +%s.%N)
    printf '%s %s START\n' "$arm" "$start"
    bash src/runtime.sh "decode_$stage" src/cpu159.py quality "$arm"
    gate=$(date +%s.%N)
    bash src/evaluate_stage.sh "$stage"
    stop=$(date +%s.%N)
    python3 - "$stage" "$start" "$gate" "$stop" <<'PY'
import sys,json
from pathlib import Path
stage=sys.argv[1]
a,b,c=map(float,sys.argv[2:])
out=dict(engine="CPU",start_epoch=a,decode_end_epoch=b,end_epoch=c,decode_wall_s=b-a,
         evaluation_wall_s=c-b,actual_end_to_end_wall_s=c-a,backend_workers=16)
with (Path("data")/stage/"pipeline_wall_receipt.json").open("x") as f:json.dump(out,f,indent=2)
PY
    printf '%s %s END\n' "$arm" "$stop"
done
