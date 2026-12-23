#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
exp=$PWD
experiments=$(dirname "$exp")
repo=$(dirname "$experiments")
ref="$(cd "$repo/../.." && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$exp/raw/mpl"
sha256sum --quiet -c config/frozen.sha256 config/before_training.sha256 config/live.sha256
sha256sum --quiet -c config/checkpoints.sha256
launcher="$experiments/innovation2-wave48/src/launch.py"
while read -r block k seed tape arm; do
 out="$exp/raw/live-$block-$k-$arm"
 if [[ -e "$out/runtime.json" && -e "$out-generate/results.json" ]]; then continue; fi
 if [[ -e "$out" || -e "$out-generate" ]]; then echo "Incomplete arm, inspect before continuing: $out"; exit 2; fi
 echo "$block $k $seed $tape $arm" | tee -a logs/schedule.log
 taskset -c 0,2,4,6,8,10,12,14,16 python -B "$launcher" auto \
  "$experiments/GPU_RECON_4090" "$ref" fenced "$out-generate" "$out" \
  --roster "$exp/config/roster-$block.json" --pools 8 --workers 6 --arm b3 --generate \
  taskset -c 16 env -u CUDA_VISIBLE_DEVICES -u NVIDIA_VISIBLE_DEVICES "$ref/.venv-gpu/bin/python" \
  -Bu "$exp/src/live.py" "$arm" "$seed" "$exp/config/roster-$block.json" "$out-generate" "$tape" > "$out.log" 2>&1
done <config/schedule.txt
echo 'all main arms finished'
for arm in A1 A1g A2 A3 A3m; do
 for sd in 14031 14047; do
  dest="$exp/raw/step-$arm-$sd"
  if [[ ! -e "$dest/done.json" ]]; then
   echo "validation $arm $sd"
   taskset -c 16 env -u CUDA_VISIBLE_DEVICES -u NVIDIA_VISIBLE_DEVICES "$ref/.venv-gpu/bin/python" \
   -Bu "$exp/src/live.py" "$arm" "$sd" validation "$dest" 0 > "$dest.log" 2>&1
  fi
 done
done
sha256sum --quiet -c config/frozen.sha256 config/live.sha256 config/checkpoints.sha256 config/before_training.sha256
