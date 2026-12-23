#!/bin/bash
set -euo pipefail
out=$(cd "$(dirname "$0")/.." && pwd)
ex=$(dirname "$out")
proj=$(dirname "$ex")
sources="$out/src:$ex/P159_supplementary_validation/src:$ex/P167_P173_computer_science_repositioning/src:$ex/P160_P166_graph_algorithm_discovery/src:$ex/P159_periodic_event_transformer_confirmation/src:$ex/P147_P153_next_generation_algorithm_discovery/src:$ex/P146_mattergpt_learning_capacity_diagnosis/src:$ex/P141_P145_transformer_property_learning/src:$ex/P135_P140_d4_algorithm_enhancement/src:$ex/P108_b2_grouped_prefix_drift:$ex/P108_b2_grouped_prefix_drift/src"
for d in "$ex"/P*; do
  case "$d" in "$out"|*/P146*) continue;; esac
  sources="$sources:$d/src:$d/scripts"
done
sources="$sources:$proj/p15_20261122/src:$proj/repositories/SLICES-v4.0.2/src:$proj/repositories/SLICES-v4.0.2/MatterGPT/1_train_generate:$proj/../slices_baseline_diagnostic_20261120/runtime/deps"
case "$1" in */repair_pilot.py) sources="$ex/P268_P290_constrained_generation_second_contribution/src:$ex/P256_P260_apcl_teacher_distillation/src:$ex/P225_P246_twenty_algorithm_discovery/src:$ex/P216_P220_ar_fixed_k2/src:$sources";; esac
export PYTHONPATH="$sources"
export CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONHASHSEED=0
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export TMPDIR="$out/raw/cache/tmp" XDG_CACHE_HOME="$out/raw/cache" MPLCONFIGDIR="$out/raw/cache/mpl"
mkdir -p "$TMPDIR" "$MPLCONFIGDIR"
exec "$proj/environment/.venv/bin/python" -u "$@"
