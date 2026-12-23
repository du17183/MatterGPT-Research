#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
exp=$PWD
experiments=$(dirname "$exp")
repo=$(dirname "$experiments")
ref="$(cd "$repo/../.." && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$exp/raw/mpl"
verify15() {
 sha256sum --quiet -c config/prepanel.sha256 config/before_live.sha256
 (cd ../innovation2-batch14 && sha256sum --quiet -c config/*.sha256 Batch14_SHA256SUMS)
}
verify15
python -B -c 'import json; assert json.load(open("results/calibration.json"))["status"]=="OPEN";assert len(open("config/schedule.txt").readlines())==60'
launcher="$experiments/innovation2-wave48/src/launch.py"
while read -r block k seed tape arm; do
 out="$exp/raw/live-$block-$k-$arm"
 if [[ -e "$out/runtime.json" && -e "$out-generate/results.json" ]]; then continue; fi
 if [[ -e "$out" || -e "$out-generate" ]]; then echo "Incomplete arm: $out"; exit 2; fi
 echo "$block $k $seed $tape $arm" | tee -a logs/schedule.log
 taskset -c 0,2,4,6,8,10,12,14,16 python -B "$launcher" auto \
  "$experiments/GPU_RECON_4090" "$ref" fenced "$out-generate" "$out" \
  --roster "$exp/config/roster-$block.json" --pools 8 --workers 6 --arm b3 --generate \
  taskset -c 16 env -u CUDA_VISIBLE_DEVICES -u NVIDIA_VISIBLE_DEVICES "$ref/.venv-gpu/bin/python" \
  -Bu "$experiments/innovation2-batch14/src/live.py" "$arm" "$seed" "$exp/config/roster-$block.json" "$out-generate" "$tape" > "$out.log" 2>&1
done <config/schedule.txt
verify15
echo 'all finished'
