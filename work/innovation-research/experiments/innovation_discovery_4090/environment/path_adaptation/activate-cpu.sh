#!/usr/bin/env bash
# Source this file from Bash to select the local frozen CPU environment.
mattergpt_repo=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
mattergpt_workspace=$(dirname -- "$mattergpt_repo")
mattergpt_gcc="$mattergpt_workspace/work/gcc-bootstrap/tool/usr"
mattergpt_gh="$mattergpt_workspace/work/gh-bootstrap"
source "$mattergpt_repo/.venv-rebuild/bin/activate" || return
export PATH="$mattergpt_gcc/bin:$mattergpt_gh/tool/usr/bin:$PATH"
export LD_LIBRARY_PATH="$mattergpt_gcc/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export GH_CONFIG_DIR="$mattergpt_gh/config" GH_NO_UPDATE_NOTIFIER=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' PYTHONNOUSERSITE=1
export PIP_CACHE_DIR="$mattergpt_workspace/work/pip-cache"
unset mattergpt_repo mattergpt_workspace mattergpt_gcc mattergpt_gh
