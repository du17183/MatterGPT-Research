#!/usr/bin/env bash
set -e
root117="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source "$(dirname "$root117")/P116_independent_target_generalization/src/runtime.sh"
p13="@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_mattersim_p13"
export PYTHONPATH="$root117/src:$p13/src:$PYTHONPATH"
export CUDA_VISIBLE_DEVICES="" TMPDIR="$root117/logs/tmp" XDG_CACHE_HOME="$root117/logs/cache"
export TORCH_HOME="$XDG_CACHE_HOME/torch" MPLCONFIGDIR="$XDG_CACHE_HOME/mpl"
mkdir -p "$TMPDIR" "$TORCH_HOME" "$MPLCONFIGDIR"
