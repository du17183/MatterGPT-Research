#!/usr/bin/env bash
# Launch from the shared workspace root. Only read stored data and calculate statistics.
set -euo pipefail
w=work/innovation-research/experiments/innovation2-historical-audit-wave43
ref=slices-inverse-generation
ex="$ref/recovery_assets/extracted/base-combined"
py="$ref/.venv-rebuild/bin/python"
export CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
W43_RESULTS=$(mktemp -d /tmp/w43-historical-audit.XXXXXXXX)
export W43_RESULTS
echo "New results directory $W43_RESULTS"
"$py" -B "$ref/.rebuild_local/replay_original_p406.py" "$ex" "$W43_RESULTS/p406-replay"
"$py" -B "$ref/.rebuild_local/replay_original_p410.py" "$ex" "$W43_RESULTS/p410-replay.json" --p116 "$ex/experiments/P116_independent_target_generalization"
"$py" -B "$w/src/audit_archive.py"
"$py" -B "$w/src/check_lineage.py"
for file in p406-replay/p406_original_metrics.json p406-replay/p406_per_case.csv p410-replay.json p402-p403-mechanism.json p406-full-audit.json p406-all-arms.csv b3-file-audit.json b3-lineage.json p410-by-target.csv history-index.json history-coverage.json; do
    cmp "$W43_RESULTS/$file" "$w/raw/$file"
    echo "MATCH $file"
done
