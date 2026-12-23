#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/../../../../.." && pwd)
r="$root/slices-inverse-generation"
e="$root/work/innovation-research/experiments/N14_deep_4090"
while ! test -s "$e/logs/external_window.time"; do sleep 4; done
source "$r/.rebuild_local/activate-cpu.sh"
p="$e/confirmation/proxy"
python -B "$e/source/confirmation_proxies.py" "$e" prepare
export SLICES_UPSTREAM="$r/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2" SLICES_DEVICE=cpu
export MPLCONFIGDIR="$e/environment/matplotlib" XDG_CACHE_HOME="$p/cache" DGLDEFAULTDIR="$p/cache/dgl" DGLBACKEND=pytorch
mkdir -p "$XDG_CACHE_HOME"
force="$r/recovery_assets/restored/experiments/P407_P410_final_system_integration_and_thesis_freeze/runtime/nequip"
evals=$(find "$r/recovery_assets/extracted/supplement/d4-alignn-frozen-evaluators" -name 'mp_e_form_alignnn_candidate.zip' -printf '%h\n' -quit)
m="$r/.rebuild_local/local-candidate-pool.py"
/usr/bin/time -o "$p/p0.time" -f '%e,%U,%S,%x' python -B "$m" p0 "$p" --upstream "$SLICES_UPSTREAM" --model-l "$force"/NequIP-OAM-L-*.pth > "$p/p0.log" 2>&1
/usr/bin/time -o "$p/alignn.time" -f '%e,%U,%S,%x' "$r/.venv-alignn/bin/python" -B "$m" alignn "$p" --evaluators "$evals" > "$p/alignn.log" 2>&1
python -B "$e/source/confirmation_proxies.py" "$e" analyze
