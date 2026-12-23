#!/usr/bin/env bash
set -euo pipefail
r="$1/slices-inverse-generation"
e="$1/work/innovation-research/experiments/innovation_discovery_4090"
count=$(wc -l < "$e/confirmation/execution.log")
[[ "$count" = 192 ]]
source "$r/.rebuild_local/activate-cpu.sh"
export MPLCONFIGDIR="$e/environment/matplotlib" SLICES_DEVICE=cpu
export SLICES_UPSTREAM="$r/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
p="$e/confirmation/proxy"
python -B "$e/scripts/prepare_external_proxy.py" "$e"
export XDG_CACHE_HOME="$p/cache" DGLDEFAULTDIR="$p/cache/dgl" DGLBACKEND=pytorch
mkdir -p "$XDG_CACHE_HOME"
w="$r/recovery_assets/restored/experiments/P407_P410_final_system_integration_and_thesis_freeze/runtime/nequip"
a=$(find "$r/recovery_assets/extracted/supplement/d4-alignn-frozen-evaluators" -name mp_e_form_alignnn_candidate.zip -printf '%h\n' -quit)
tool="$r/.rebuild_local/local-candidate-pool.py"
/usr/bin/time -o "$p/p0.time" -f '%e,%U,%S,%x' python -B "$tool" p0 "$p" --upstream "$SLICES_UPSTREAM" --model-l "$w"/NequIP-OAM-L-*.pth > "$p/p0.log" 2>&1
/usr/bin/time -o "$p/alignn.time" -f '%e,%U,%S,%x' "$r/.venv-alignn/bin/python" -B "$tool" alignn "$p" --evaluators "$a" > "$p/alignn.log" 2>&1
