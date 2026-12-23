#!/usr/bin/env bash
p116="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source <(sed '/^mkdir -p/d; s|^p115=.*|p115="$(dirname "$p116")/P115_c2_d4_integrated_validation"|' "$(dirname "$p116")/P115_c2_d4_integrated_validation/src/runtime.sh")
export PY116="$PY115"
export PYTHONPATH="$p116/src:$(dirname "$p116")/P26_dataset_reconstruction/src:$PYTHONPATH"
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
export TMPDIR="$p116/logs/tmp" XDG_CACHE_HOME="$p116/logs/cache"
export MPLCONFIGDIR="$XDG_CACHE_HOME/mpl" DGLDEFAULTDIR="$XDG_CACHE_HOME/dgl" TORCH_HOME="$XDG_CACHE_HOME/torch"
export CUDA_CACHE_PATH="$XDG_CACHE_HOME/cuda" NEQUIP_CACHE_DIR="$XDG_CACHE_HOME/nequip" HF_HOME="$XDG_CACHE_HOME/hf"
export SLICES_MODEL_CACHE="$XDG_CACHE_HOME/slices_nequip" TRITON_CACHE_DIR="$XDG_CACHE_HOME/triton"
mkdir -p "$TMPDIR" "$MPLCONFIGDIR" "$DGLDEFAULTDIR" "$TORCH_HOME" "$SLICES_MODEL_CACHE"
