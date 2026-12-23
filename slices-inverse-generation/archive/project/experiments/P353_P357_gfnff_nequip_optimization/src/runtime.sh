#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
PROJ=$(dirname "$(dirname "$ROOT")")
EX=$(dirname "$ROOT")
P96="$EX/P96_component_aware_backend_repair"
export PYTHONPATH="$ROOT/src:$EX/P348_P352_structure_aware_differentiation/src:$EX/P343_P347_gfnff_gradient_solver_discovery/src:$EX/P338_P342_p96_dependency_solver_optimization/src:$EX/P314_P337_p96_reconstruction_optimization/src:@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_sli2cry_p6/src:$P96/src:$PROJ/repositories/SLICES-v4.0.2/src:$EX/P95_reconstruction_property_bottleneck_attribution/src:$EX/P75_component_aware_reconstruction/src:$EX/P74_disconnected_graph_reconstruction_audit/src:$EX/P53_periodic_graph_relation_prediction/src:$EX/P73_c2_failure_mechanism_audit/src"
export CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 SLICES_DEVICE=cpu
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONHASHSEED=0
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 SLICES_TORCH_THREADS=1
export TMPDIR="$ROOT/runtime/tmp" XDG_CACHE_HOME="$ROOT/runtime/cache" MPLCONFIGDIR="$ROOT/runtime/cache/mpl"
export SLICES_MODEL_CACHE="$ROOT/runtime/cache/nequip"
export NEQUIP_CACHE_DIR="$ROOT/runtime/cache/nequip_runtime" HF_HOME="$ROOT/runtime/cache/hf" DGLDEFAULTDIR="$ROOT/runtime/cache/dgl"
mkdir -p "$TMPDIR" "$MPLCONFIGDIR" "$NEQUIP_CACHE_DIR" "$DGLDEFAULTDIR"
for k in S L; do
 file="NequIP-OAM-$k-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth"
 case "$k" in
  S) sha=19ace91e7fc1a2eaf457628db25b32935948b5fe29ea28f516e81bf531660c0b ;;
  L) sha=d5471e528161b67b74391917e190aefcac87b4dc8650eb7b2af4ec56aa6bd04e ;;
 esac
 if [ ! -r "$SLICES_MODEL_CACHE/$file" ]; then cp "$P96/runtime/cache/nequip/$file" "$SLICES_MODEL_CACHE/$file"; fi
 printf '%s  %s\n' "$sha" "$SLICES_MODEL_CACHE/$file" | sha256sum -c --quiet
done
phase=$1; shift
exec /usr/bin/time -v -o "logs/$phase.resources.txt" "$PROJ/environment/.venv/bin/python" -u "$@" >"logs/$phase.log" 2>&1
