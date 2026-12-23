#!/bin/bash
set -euo pipefail
out=$(cd "$(dirname "$0")/.." && pwd)
ex=$(dirname "$out")
proj=$(dirname "$ex")
old="$ex/P348_P352_structure_aware_differentiation"
export PYTHONPATH="$old/src:$ex/P343_P347_gfnff_gradient_solver_discovery/src:$ex/P338_P342_p96_dependency_solver_optimization/src:$ex/P314_P337_p96_reconstruction_optimization/src:$proj/../experiments/20261121_compute-1_sli2cry_p6/src:$ex/P96_component_aware_backend_repair/src:$proj/repositories/SLICES-v4.0.2/src:$ex/P95_reconstruction_property_bottleneck_attribution/src:$ex/P75_component_aware_reconstruction/src:$ex/P74_disconnected_graph_reconstruction_audit/src:$ex/P53_periodic_graph_relation_prediction/src:$ex/P73_c2_failure_mechanism_audit/src"
export CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 SLICES_DEVICE=cpu
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONHASHSEED=0
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export TMPDIR="$out/evidence/runtime/tmp" XDG_CACHE_HOME="$out/evidence/runtime" MPLCONFIGDIR="$out/evidence/runtime/mpl"
mkdir -p "$TMPDIR" "$MPLCONFIGDIR"
exec "$proj/environment/.venv/bin/python" -u "$@"
