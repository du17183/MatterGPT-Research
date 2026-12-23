#!/usr/bin/env bash
set -euo pipefail
root="$1"
ref="$root/slices-inverse-generation"
research="$root/work/innovation-research/experiments/innovation_discovery_4090"
online="$research/baselines/online"
b="$online/baselines"
mkdir -p "$b/p96" "$b/pipeline/evaluation/work" "$b/pipeline/cache" "$online/datasets"
ln -s "$research/datasets/development_queue.local.json" "$online/datasets/development_queue.local.json"
source "$ref/.rebuild_local/activate-cpu.sh"
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1 MPLCONFIGDIR="$research/environment/matplotlib"
export SLICES_UPSTREAM="$ref/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2" SLICES_DEVICE=cpu
export XDG_CACHE_HOME="$b/pipeline/cache" DGLDEFAULTDIR="$b/pipeline/cache/dgl" DGLBACKEND=pytorch
weights="$ref/local_runs/run-fetch-resumed/assets/weights"
env BASELINE_ONLINE=1 CUDA_VISIBLE_DEVICES=0 NVIDIA_VISIBLE_DEVICES=0 /usr/bin/time -o "$online/generation.time" -f '%e,%U,%S,%x' \
 "$ref/.venv-gpu/bin/python" "$research/scripts/gpu_baseline.py" "$ref" "$online" "$SLICES_UPSTREAM" "$weights" > "$online/generation.log" 2>&1
for i in 0 1 2 3 4 5 6 7; do
  /usr/bin/time -o "$b/p96/b3-$i.time" -f '%e,%U,%S,%x' timeout 125 bash "$research/scripts/run_p96_local.sh" "$root" "$b/generation-b8.json" "$b/p96/draw-$i" b3 "$i" > "$b/p96/b3-$i.log" 2>&1
done
python -B "$research/scripts/pipeline_records.py" "$online"
force="$ref/recovery_assets/restored/experiments/P407_P410_final_system_integration_and_thesis_freeze/runtime/nequip"
evaluators=$(find "$ref/recovery_assets/extracted/supplement/d4-alignn-frozen-evaluators" -name 'mp_e_form_alignnn_candidate.zip' -printf '%h\n' -quit)
model="$ref/.rebuild_local/local-candidate-pool.py"
p="$b/pipeline"
/usr/bin/time -o "$b/p0.time" -f '%e,%U,%S,%x' python -B "$model" p0 "$p" --upstream "$SLICES_UPSTREAM" --model-l "$force"/NequIP-OAM-L-*.pth > "$b/p0.log" 2>&1
/usr/bin/time -o "$b/alignn.time" -f '%e,%U,%S,%x' "$ref/.venv-alignn/bin/python" -B "$model" alignn "$p" --evaluators "$evaluators" > "$b/alignn.log" 2>&1
/usr/bin/time -o "$b/d4.time" -f '%e,%U,%S,%x' python -B "$model" select "$p" --select 3 > "$b/d4.log" 2>&1
