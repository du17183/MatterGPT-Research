#!/usr/bin/env bash
set -euo pipefail
e=$(cd -- "$(dirname -- "$0")/.." && pwd)
r=$(cd -- "$e/../.." && pwd)
root=$(cd -- "$r/../.." && pwd)
m="$root/slices-inverse-generation"
w="$r/experiments/innovation2-wave2"
source "$m/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
finish(){
  local cpus="$1"; shift
  for arm in "$@"; do
    out="$e/raw/303-blind-p96-$arm"
    taskset -c "$cpus" python -B "$w/src/pipeline_adapter.py" "$r/experiments/GPU_RECON_4090" "$m" stream-d4-warm       "$e/raw/303-blind-generate/$arm" "$out" --roster "$e/config/303-blind.json" --pools 16       --workers 4 --arm b3 >"$out.log" 2>&1
  done
}
finish 0,2,4,6,8,10 iid arithmetic-hidden & a=$!
finish 1,3,5,7,9,11 arithmetic-id arithmetic-graph & b=$!
finish 15,17,19,21,23,25 arithmetic-tour arithmetic-graph-reflect arithmetic-learned-state & c=$!
wait "$a"; wait "$b"; wait "$c"
python3 "$r/experiments/innovation2-wave3/src/assess_pipeline.py" "$e/raw/303-blind-quality.json"   "$e"/raw/303-blind-p96-{iid,arithmetic-id,arithmetic-tour,arithmetic-graph,arithmetic-graph-reflect,arithmetic-hidden,arithmetic-learned-state}
