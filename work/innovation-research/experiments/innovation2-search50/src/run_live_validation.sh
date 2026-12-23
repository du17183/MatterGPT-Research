#!/usr/bin/env bash
# Real GPU generation publishes complete pools to the frozen P96/P0/ALIGNN/D4 chain.
set -euo pipefail
exp=$(cd -- "$(dirname -- "$0")/.." && pwd)
repo=$(cd -- "$exp/../.." && pwd)
base=$(cd -- "$repo/../.." && pwd)
ref="$base/slices-inverse-generation"
g="$repo/experiments/GPU_RECON_4090"
gcc_root="$base/work/gcc-bootstrap/tool/usr"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PATH="$gcc_root/bin:$PATH"
export LD_LIBRARY_PATH="$gcc_root/lib/x86_64-linux-gnu:$gcc_root/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export TRITON_CACHE_DIR="$exp/raw/triton-cache" CC="$gcc_root/bin/gcc"
source "$ref/.rebuild_local/activate-cpu.sh"
run_arm() {
  local label=$1
  local engine=$2
  local schedule=$3
  local -a flags=()
  if [[ $schedule == bounded ]]; then
    flags=(--pool-limit 1)
  else
    flags=(--generation-barrier)
  fi
  taskset -c 0,2,4,6,8,10,12,14 python -B "$g/source/pipeline.py" "$exp/raw/live-$label-gen" "$exp/raw/live-$label" \
    --roster "$g/datasets/D_reserve.local.json" --arm b3 --pools 2 --workers 4 "${flags[@]}" --generate \
    taskset -c 10 "$ref/.venv-gpu/bin/python" -B "$exp/src/branch_condition_decode.py" "$repo" "$ref" "$exp/raw/live-$label-gen" \
    --device cuda --source-pools "$exp/raw/reserve-source-generation" --roster "$g/datasets/D_reserve.local.json" \
    --pool-id 0 2 --workload late --kv-budget-mib 320 --seed 48097013 --pipeline-mode "$engine" \
    > "$exp/raw/live-$label.log" 2>&1
}
case "${1:-paired}" in
  paired)
    run_arm dense-barrier dense barrier
    run_arm compact-bounded compact_prefix bounded
    ;;
  dense-corrected)
    run_arm dense-barrier-corrected dense barrier
    ;;
  compact-corrected)
    run_arm compact-bounded-corrected compact_prefix bounded
    ;;
esac
