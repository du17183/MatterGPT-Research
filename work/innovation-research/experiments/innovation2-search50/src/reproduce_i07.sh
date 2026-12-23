#!/usr/bin/env bash
# Run one paired benchmark in a fresh output directory.
set -euo pipefail
if [[ $# != 2 ]]; then
  printf 'Usage: %s {fixed|elastic|natural} OUTPUT_DIRECTORY\n' "${0##*/}" >&2
  exit 64
fi
exp=$(cd -- "$(dirname -- "$0")/.." && pwd)
repo=$(cd -- "$exp/../.." && pwd)
base=$(cd -- "$repo/../.." && pwd)
ref="$base/slices-inverse-generation"
g="$repo/experiments/GPU_RECON_4090"
gcc_root="$base/work/gcc-bootstrap/tool/usr"
export CUDA_VISIBLE_DEVICES=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export PATH="$gcc_root/bin:$PATH" CC="$gcc_root/bin/gcc"
export LD_LIBRARY_PATH="$gcc_root/lib/x86_64-linux-gnu:$gcc_root/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export TRITON_CACHE_DIR="$exp/raw/triton-cache"
case "$1" in
  fixed) flags=(--workload late --kv-budget-mib 320 512 --scans 3 --seed 48090013) ;;
  elastic) flags=(--workload late --kv-budget-mib 160 320 512 --scans 5 --reserve-suffix 48 --seed 48091013) ;;
  natural) flags=(--workload natural --kv-budget-mib 512 --scans 3 --seed 48092013) ;;
  *) exit 64 ;;
esac
exec "$ref/.venv-gpu/bin/python" -B "$exp/src/branch_condition_decode.py" "$repo" "$ref" "$2" \
  --device cuda --source-pools "$exp/raw/reserve-source-generation" --roster "$g/datasets/D_reserve.local.json" \
  --pool-id 0 1 2 3 4 5 6 7 8 9 10 "${flags[@]}"
