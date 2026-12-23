#!/usr/bin/env bash
set -euo pipefail
root="$1"
r="$root/slices-inverse-generation"
repo="$root/work/innovation-research"
e="$repo/experiments/N14_deep_4090"
old="$repo/experiments/innovation_discovery_4090"
s="$e/system"
source "$r/.rebuild_local/activate-cpu.sh"
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 MPLCONFIGDIR="$e/environment/matplotlib"
export SLICES_DEVICE=cpu SLICES_UPSTREAM="$r/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
force="$r/recovery_assets/restored/experiments/P407_P410_final_system_integration_and_thesis_freeze/runtime/nequip"
evals=$(find "$r/recovery_assets/extracted/supplement/d4-alignn-frozen-evaluators" -name 'mp_e_form_alignnn_candidate.zip' -printf '%h\n' -quit)
weights="$r/local_runs/run-fetch-resumed/assets/weights"
mkdir -p "$s/shared/baselines" "$s/shared/datasets"
ln -s "$old/datasets/development_queue.local.json" "$s/shared/datasets/development_queue.local.json"
env BASELINE_ONLINE=1 CUDA_VISIBLE_DEVICES=0 NVIDIA_VISIBLE_DEVICES=0 /usr/bin/time -o "$s/generation.time" -f '%e,%U,%S,%x' \
  "$r/.venv-gpu/bin/python" "$old/scripts/gpu_baseline.py" "$r" "$s/shared" "$SLICES_UPSTREAM" "$weights" > "$s/generation.log" 2>&1
g="$s/shared/baselines/generation-b8.json"
for arm in b3 deep_trf_slots; do
    a="$s/$arm"
    b="$a/baselines"
    p="$b/pipeline"
    mkdir -p "$b/p96" "$p/evaluation/work" "$p/cache"
    ln -s "$s/shared/datasets" "$a/datasets"
    ln -s "$g" "$b/generation-b8.json"
    export XDG_CACHE_HOME="$p/cache" DGLDEFAULTDIR="$p/cache/dgl" DGLBACKEND=pytorch
    for i in 0 1 2 3 4 5 6 7; do
        /usr/bin/time -o "$b/p96/draw-$i.time" -f '%e,%U,%S,%x' taskset -c 31 timeout 125 \
          env P96_EXTERNAL_FALLBACK=1 bash "$e/source/run_worker.sh" "$g" "$b/p96/draw-$i" "$arm" "$i" > "$b/p96/draw-$i.log" 2>&1
    done
    python -B "$old/scripts/pipeline_records.py" "$a"
    t="$r/.rebuild_local/local-candidate-pool.py"
    /usr/bin/time -o "$b/p0.time" -f '%e,%U,%S,%x' python -B "$t" p0 "$p" --upstream "$SLICES_UPSTREAM" --model-l "$force"/NequIP-OAM-L-*.pth > "$b/p0.log" 2>&1
    /usr/bin/time -o "$b/alignn.time" -f '%e,%U,%S,%x' "$r/.venv-alignn/bin/python" -B "$t" alignn "$p" --evaluators "$evals" > "$b/alignn.log" 2>&1
    /usr/bin/time -o "$b/d4.time" -f '%e,%U,%S,%x' python -B "$t" select "$p" --select 3 > "$b/d4.log" 2>&1
done
