set -eu
cd "$(dirname "${BASH_SOURCE[0]}")"
export Z="$PWD" R="$(cd ../..;pwd)"
export G="$R/outputs/Ordered_Cycles_20261222"
export P="$R/outputs/P96_Bottleneck_20261222"
export E="$R/work/innovation-research/experiments" X="$R/slices-inverse-generation"
export W44=$(echo "$E"/innovation2-*-wave44) W46=$(echo "$E"/innovation2-*-wave46)
export PY=$W44/env/E1/bin/python
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONHASHSEED=44086 
export PATH="$R/work/gcc-bootstrap/tool/usr/bin:$PATH" LD_LIBRARY_PATH="$R/work/gcc-bootstrap/tool/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
mkdir -p build config src data logs raw results

export OLD=$R/outputs/Root_Translation_20261222
export LAST="$R/outputs/Lift_Falsification_20261223" A="$X/archive/project/experiments" UP="$X/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
export PRE="$R/outputs/Charge_Audit_20261223" Q="$E/innovation2-q09" PLY="$E/innovation2-polymorph-gap" M="$E/innovation2-batch14"
