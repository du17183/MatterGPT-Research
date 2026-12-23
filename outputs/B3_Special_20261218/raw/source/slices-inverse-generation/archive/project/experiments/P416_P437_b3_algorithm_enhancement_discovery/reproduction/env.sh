#!/bin/bash
set -euo pipefail
out=$(cd "$(dirname "$0")/.." && pwd)
ex=$(dirname "$out")
project=$(dirname "$ex")
cache="$out/runtime"
mkdir -p "$cache"/{tmp,xdg,nequip,hf,mpl,nequip_runtime,dgl}
s01="$ex/P381_P386_workload_aware_heterogeneous_scheduling"
p96="$ex/P96_component_aware_backend_repair"
for size in S L; do
  file="NequIP-OAM-${size}-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth"
  test -f "$cache/nequip/$file" || cp "$p96/runtime/cache/nequip/$file" "$cache/nequip/$file"
done
(cd "$cache/nequip" && printf '%s\n' '19ace91e7fc1a2eaf457628db25b32935948b5fe29ea28f516e81bf531660c0b  NequIP-OAM-S-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth' 'd5471e528161b67b74391917e190aefcac87b4dc8650eb7b2af4ec56aa6bd04e  NequIP-OAM-L-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth' | sha256sum -c --quiet)
frozen="$ex/P401_P406_ordered_fp64_algorithm_refinement"
if [[ "${P437_FULL:-0}" == 1 ]]; then frozen="$ex/P407_P410_final_system_integration_and_thesis_freeze"; fi
sources="$out/src:$frozen/src:$frozen/P403_physical_evaluation_budget:$s01/src:$s01/P382_scheduler_implementation:$project/p15_20261122/src:$project/repositories/SLICES-v4.0.2/src:$ex/P108_b2_grouped_prefix_drift:$project/../experiments/20261121_h20-1_sli2cry_p6/src"
for no in 348 343 338 314 268 256 251 225 216 206 200 195 185 180 174 167 160 159 147 146 141 135 116 115 113 112 111 110 109 108 107 97 93 92 88 87 86 85 82 81 79 77 76X 76R 76 104 103 101 96 95 75 74 73 65 63 62 53 46 45 44 43 38 30 28 27 26 24 18 17 16; do
  dirs=("$ex"/P"$no"_*)
  if test -d "${dirs[0]}"; then sources="$sources:${dirs[0]}/src:${dirs[0]}/scripts"; fi
done
export PYTHONPATH="$sources:$project/repositories/SLICES-v4.0.2/MatterGPT/1_train_generate:$project/../experiments/20261121_h20-1_mattergpt_p10/src:$project/../slices_baseline_diagnostic_20261120/runtime/deps"
export CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 SLICES_DEVICE=cpu DGLBACKEND=pytorch MPLBACKEND=Agg
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONHASHSEED=0
export OMP_NUM_THREADS=1 OMP_THREAD_LIMIT=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 SLICES_TORCH_THREADS=1
export TMPDIR="$cache/tmp" XDG_CACHE_HOME="$cache/xdg" MPLCONFIGDIR="$cache/mpl" DGLDEFAULTDIR="$cache/dgl"
export SLICES_MODEL_CACHE="$cache/nequip" NEQUIP_CACHE_DIR="$cache/nequip_runtime" HF_HOME="$cache/hf"
export SLICES_NEQUIP_MODEL_S="$cache/nequip/NequIP-OAM-S-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth"
export SLICES_NEQUIP_MODEL_L="$cache/nequip/NequIP-OAM-L-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth"
py="$project/environment/.venv/bin/python"
if [[ "$1" == alignn ]]; then
    py="$project/../matinvent_cpu_environments_20261116b/Env-A/bin/python"
    shift
fi
exec "$py" -u "$@"
