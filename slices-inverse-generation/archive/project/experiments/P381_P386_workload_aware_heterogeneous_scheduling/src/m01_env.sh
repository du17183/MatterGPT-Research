#!/bin/bash
set -euo pipefail
out=$(cd "$(dirname "$0")/.." && pwd)
root=$(dirname "$(dirname "$out")")
ex="$root/experiments"
p45="$ex/P45_advanced_sequence_architecture"
export PYTHONPATH="$root/repositories/SLICES-v4.0.2/src:$p45/src:$ex/P44_grammar_aware_event_denoising/src:$ex/P43_structured_sequence_research/scripts:$ex/P38_token_level_diversity_attribution/src:$ex/P18_graph_attention_cpu/src:$ex/P30_constrained_curriculum/src:$ex/P28_fudge_mbr/src:$ex/P27_pretrain_transfer/src:$ex/P26_dataset_reconstruction/src:$ex/P24_nlp_training_algorithms/src:$ex/P17_cross_attention/src:$root/p15_20261122/src:$ex/P16_constraint_validation/src"
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
export CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 SLICES_DEVICE=cpu
export XDG_CACHE_HOME="$out/M01_GoldAnchor_CPU_Sidecar/runtime" TMPDIR="$out/M01_GoldAnchor_CPU_Sidecar/runtime/tmp"
export MPLCONFIGDIR="$XDG_CACHE_HOME/mpl" TORCH_HOME="$XDG_CACHE_HOME/torch"
mkdir -p "$TMPDIR" "$MPLCONFIGDIR" "$TORCH_HOME"
exec "$root/environment/.venv/bin/python" -u "$@"
