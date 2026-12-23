#!/usr/bin/env bash
# Start with one authentic request and continue to an eight-candidate pool.
set -euo pipefail
[[ $# == 2 ]] || { printf 'Usage: %s <verified-fetch-directory> <new-output-directory>\n' "$0" >&2; exit 2; }
repo=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$repo/.rebuild_local/activate-cpu.sh"
fetch=$(CDPATH= cd -- "$1" && pwd)
mkdir -- "$2"
root=$(CDPATH= cd -- "$2" && pwd)
export SLICES_UPSTREAM="$fetch/assets/SLICES-v4.0.2" MATTERGPT_WEIGHTS="$fetch/assets/weights"
SLICES_NEQUIP_MODEL_S=$(find "$repo/recovery_assets/extracted/base-combined" -name '*OAM-S-*.pth' -print -quit)
SLICES_NEQUIP_MODEL_L=$(find "$repo/recovery_assets/extracted/base-combined" -name '*OAM-L-*.pth' -print -quit)
export SLICES_NEQUIP_MODEL_S SLICES_NEQUIP_MODEL_L
export XDG_CACHE_HOME="$root/cache" MPLCONFIGDIR="$root/cache/mpl"
export DGLDEFAULTDIR="$root/cache/dgl" DGLBACKEND=pytorch SLICES_DEVICE=cpu
evaluators=$(find "$repo/recovery_assets/extracted/supplement/d4-alignn-frozen-evaluators" -name 'mp_e_form_alignnn_candidate.zip' -printf '%h\n' -quit)
mkdir -p -- "$XDG_CACHE_HOME"
tool="$repo/.rebuild_local"
for stage in single pool; do
    if [[ "$stage" == single ]]; then n=1; select_n=1; else n=8; select_n=3; fi
    {
        gen="$root/generate-$stage"
        out="$root/$stage"
        python -B "$tool/prepare-cpu-requests.py" "$gen" --seed 9301 --candidates "$n"
        python -B "$tool/run-with-frozen-mask.py" "$gen/frozen_cpu_requests.py" "$repo" "$SLICES_UPSTREAM" \
            "$MATTERGPT_WEIGHTS" "$gen/generation.json"
        python -B "$tool/local-candidate-pool.py" reconstruct "$out" --upstream "$SLICES_UPSTREAM" \
            --model-s "$SLICES_NEQUIP_MODEL_S" --model-l "$SLICES_NEQUIP_MODEL_L" --generation "$gen/generation.json" --candidates "$n"
        python -B "$tool/local-candidate-pool.py" p0 "$out" --upstream "$SLICES_UPSTREAM" --model-l "$SLICES_NEQUIP_MODEL_L"
        "$repo/.venv-alignn/bin/python" -B "$tool/local-candidate-pool.py" alignn "$out" --evaluators "$evaluators"
        python -B "$tool/local-candidate-pool.py" select "$out" --select "$select_n"
    } 2>&1 | tee "$root/$stage.log"
done
