#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
phase=$1
shift
exp=$(dirname "$PWD")
proj=$(dirname "$exp")
sources="$PWD/src:$exp/P225_P246_twenty_algorithm_discovery/src:$exp/P247_P250_prefix_future_graph_prediction/src:$exp/P124_gauge_consistent_multi_edge_geometry/src:$exp/P216_P220_ar_fixed_k2/src:$exp/P206_P210_downstream_distribution_guidance/src:$exp/P200_P205_downstream_aware_composition_generation/src:$exp/P195_P199_property_conditioned_diffusion/src:$exp/P185_P189_periodic_multiedge_diffusion/src:$exp/P180_P184_gauge_feasible_discrete_diffusion/src:$exp/P174_P179_periodic_gain_graph_diffusion/src:$exp/P174_P179_periodic_gain_graph_diffusion/src:$exp/P167_P173_computer_science_repositioning/src:$exp/P160_P166_graph_algorithm_discovery/src:$exp/P159_periodic_event_transformer_confirmation/src:$exp/P147_P153_next_generation_algorithm_discovery/src:$exp/P146_mattergpt_learning_capacity_diagnosis/src:$exp/P141_P145_transformer_property_learning/src:$exp/P135_P140_d4_algorithm_enhancement/src:$exp/P108_b2_grouped_prefix_drift:$exp/P108_b2_grouped_prefix_drift/src"
for no in 116 115 113 112 111 110 109 107 97 93 92 88 87 86 85 82 81 79 77 76X 76 104 103 101 96 95 75 74 73 65 63 62 53 46 45 44 43 38 30 28 27 26 24 18 17 16; do
  dirs=("$exp"/P"$no"_*)
  if test -d "$(printf '%s' "$dirs")"; then
    sources="$sources:$dirs/src:$dirs/scripts"
  fi
done
sources="$sources:$proj/p15_20261122/src:$proj/repositories/SLICES-v4.0.2/src:$proj/repositories/SLICES-v4.0.2/MatterGPT/1_train_generate:$proj/../experiments/20261121_compute-1_mattergpt_p10/src:$proj/../slices_baseline_diagnostic_20261120/runtime/deps"
export PYTHONPATH="$sources" OMP_NUM_THREADS="${P159S_THREADS:-1}" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
if [[ "$phase" == gpu_* && ${P218_GPU_UUID:-} == GPU-* ]]; then
  export CUDA_VISIBLE_DEVICES="$P218_GPU_UUID"
else
  export CUDA_VISIBLE_DEVICES=""
fi
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1 SLICES_DEVICE=cpu DGLBACKEND=pytorch MPLBACKEND=Agg
export XDG_CACHE_HOME="$PWD/logs/cache" TMPDIR="$PWD/logs/tmp"
export MPLCONFIGDIR="$XDG_CACHE_HOME/mpl" DGLDEFAULTDIR="$XDG_CACHE_HOME/dgl" TORCH_HOME="$XDG_CACHE_HOME/torch"
export SLICES_MODEL_CACHE="$XDG_CACHE_HOME/slices_nequip" CUDA_CACHE_PATH="$XDG_CACHE_HOME/cuda" PL_DATA_ROOT="$PWD/logs"
export NEQUIP_CACHE_DIR="$XDG_CACHE_HOME/nequip" HF_HOME="$XDG_CACHE_HOME/hf" TRITON_CACHE_DIR="$XDG_CACHE_HOME/triton"
case "$phase" in
  reconstruct*|p0*)
    export SLICES_NEQUIP_MODEL_S="$SLICES_MODEL_CACHE/NequIP-OAM-S-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth"
    export SLICES_NEQUIP_MODEL_L="$SLICES_MODEL_CACHE/NequIP-OAM-L-0.1__torchscript__cpu__torch2.9.0__nequip0.17.1.nequip.pth"
    ;;
esac
mkdir -p "$TMPDIR" "$DGLDEFAULTDIR" "$MPLCONFIGDIR" "$SLICES_MODEL_CACHE"
main_py="$proj/environment/.venv/bin/python"
if [[ "$phase" == alignn* ]]; then
  main_py="$proj/../matinvent_cpu_environments_20261116b/Env-A/bin/python"
fi
exec /usr/bin/time -v -o "logs/$phase.resources.txt" timeout "${P159S_SCOPE_TIMEOUT_S:-10800}" "$main_py" -u "$@" >"logs/$phase.log" 2>&1
