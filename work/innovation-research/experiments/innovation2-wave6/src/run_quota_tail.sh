#!/usr/bin/env bash
set -euo pipefail
e=$(cd -- "$(dirname -- "$0")/.." && pwd)
r=$(cd -- "$e/../.." && pwd)
root=$(cd -- "$r/../.." && pwd)
m="$root/slices-inverse-generation"
v="$r/experiments/innovation2-wave5"
w="$r/experiments/innovation2-wave2"
source "$m/.rebuild_local/activate-cpu.sh"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
roster="$e/config/253-roster.json"
for arm in uniform gt spectrum; do
  log="$e/raw/253-extra-generate-$arm.log"
  if [[ -s "$log" ]] && [[ ! -f "$e/raw/253-extra-generate-$arm/results.json" ]]; then
    mv "$log" "$log.first-attempt"
  fi
  CUDA_VISIBLE_DEVICES=0 taskset -c 16 "$m/.venv-gpu/bin/python" -Bu "$v/src/exclusion_decode.py"     "$r" "$m" "$e/raw/253-plans/253-roster-$arm.json" "$e/raw/253-extra-generate-$arm"     --targets 20 --batch-key batch_quota --request-suffix=-b --base-seed 9302 --seed 961253 --modes iid >"$log" 2>&1
done
second(){
  local cpus="$1" arm="$2"
  taskset -c "$cpus" python -B "$w/src/pipeline_adapter.py" "$r/experiments/GPU_RECON_4090" "$m"     stream-d4-warm "$e/raw/253-extra-generate-$arm/iid" "$e/raw/253-extra-p96-$arm"     --roster "$e/raw/253-plans/253-roster-$arm.json" --pools 20 --workers 5 --arm b3 >"$e/raw/253-extra-p96-$arm.log" 2>&1
}
second 0,2,4,6,8,10,12 uniform & a=$!
second 1,3,5,7,9,11,13 gt & b=$!
second 15,17,19,21,23,25,27 spectrum & c=$!
wait "$a"; wait "$b"; wait "$c"
CUDA_VISIBLE_DEVICES="" taskset -c 0,2,4,6,8,10,12,14 python -B "$e/src/merge_pools.py"   "$r" "$m" "$roster" "$e/raw/253-pilot-p96" "$e/raw" "$e/raw/253-merged" --workers 6 >"$e/raw/253-merged.log" 2>&1
