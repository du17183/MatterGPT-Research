set -euo pipefail
export D=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$D";export R=$(cd ../.. && pwd) 
export H=$R/outputs/Thesis_Phase2_20261222
export B=$R/outputs/B3_Special_20261218 T=$R/outputs/Thesis_Final_Preparation
export X=$R/slices-inverse-generation E=$R/work/innovation-research/experiments
export A=$X/archive/project/experiments UP=$X/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2
for n in 44 46 47; do declare -gx W$n=$(echo "$E"/innovation2-*-wave$n);done
export PY=$W44/env/E1/bin/python
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' SLICES_DEVICE=cpu HF_HUB_OFFLINE=1 W44_KERNEL=strict
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 BLIS_NUM_THREADS=1
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=44001
export PATH="$R/work/gcc-bootstrap/tool/usr/bin:$PATH" LD_LIBRARY_PATH="$R/work/gcc-bootstrap/tool/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export MPLCONFIGDIR="$D/build/mpl" XDG_CACHE_HOME="$D/build/cache" DGLBACKEND=pytorch DGLDEFAULTDIR="$D/build/dgl" TORCH_HOME="$D/build/torch" SLICES_MODEL_CACHE="$D/build/nequip"
export PYTHONPATH=$H/src:$E/N14_deep_4090/source
mkdir -p build/{work,nequip,dgl,torch} logs raw results config

export OLD=$R/outputs/B3_Rescue_20261222 CORE=$UP/src/slices
export PYTHONPATH=$PYTHONPATH:$OLD/src
