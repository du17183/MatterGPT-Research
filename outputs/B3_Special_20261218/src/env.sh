set -euo pipefail
export D=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export root=$(cd "$D/../.." && pwd)
export E="$root/work/innovation-research/experiments" ref="$root/slices-inverse-generation"
export P="$ref/archive/project/experiments"
for n in {43..47}; do declare -gx W$n=$(echo "$E"/innovation2-*-wave$n);done
export PY="$W44/env/E1/bin/python"
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' SLICES_DEVICE=cpu HF_HUB_OFFLINE=1 W44_KERNEL=strict
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 BLIS_NUM_THREADS=1
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=44001
export PATH="$root/work/tex-bootstrap/install/.TinyTeX/bin/x86_64-linux:$root/work/gcc-bootstrap/tool/usr/bin:$PATH" LD_LIBRARY_PATH="$root/work/gcc-bootstrap/tool/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export MPLCONFIGDIR="$D/build/mpl" XDG_CACHE_HOME="$D/build/cache" TEXMFVAR="$D/build/texvar"
cd "$D"
