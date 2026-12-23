#!/bin/bash
set -euo pipefail
out=$(cd "$(dirname "$0")/.." && pwd)
ex=$(dirname "$out")
project=$(dirname "$ex")
old="$ex/P348_P352_structure_aware_differentiation"
p96="$ex/P96_component_aware_backend_repair"
cache="$out/raw/fd_cache"
mkdir -p "$cache"/{tmp,xdg,nequip,hf,mpl,nequip_runtime}
for size in S L; do
  file="NequIP-OAM-${size}-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth"
  test -f "$cache/nequip/$file" || cp "$p96/runtime/cache/nequip/$file" "$cache/nequip/$file"
done
(cd "$cache/nequip" && printf '%s\n' '19ace91e7fc1a2eaf457628db25b32935948b5fe29ea28f516e81bf531660c0b  NequIP-OAM-S-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth' 'd5471e528161b67b74391917e190aefcac87b4dc8650eb7b2af4ec56aa6bd04e  NequIP-OAM-L-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth' | sha256sum -c --quiet)
export PYTHONPATH="$old/src:$ex/P343_P347_gfnff_gradient_solver_discovery/src:$ex/P338_P342_p96_dependency_solver_optimization/src:$ex/P314_P337_p96_reconstruction_optimization/src:$project/../experiments/20261121_compute-1_sli2cry_p6/src:$p96/src:$project/repositories/SLICES-v4.0.2/src:$ex/P95_reconstruction_property_bottleneck_attribution/src:$ex/P75_component_aware_reconstruction/src:$ex/P74_disconnected_graph_reconstruction_audit/src:$ex/P53_periodic_graph_relation_prediction/src:$ex/P73_c2_failure_mechanism_audit/src"
export CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 SLICES_DEVICE=cpu
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONHASHSEED=0
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 SLICES_TORCH_THREADS=1
export TMPDIR="$cache/tmp" XDG_CACHE_HOME="$cache/xdg" MPLCONFIGDIR="$cache/mpl"
export SLICES_MODEL_CACHE="$cache/nequip" NEQUIP_CACHE_DIR="$cache/nequip_runtime" HF_HOME="$cache/hf"
if [[ "${1:-}" == "tiling" ]]; then exec "$project/environment/.venv/bin/python" -u "$out/src/fd_tiling.py"; fi
exec "$project/environment/.venv/bin/python" -u "$out/src/ordered_fd.py" "$@"
