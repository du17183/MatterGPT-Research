#!/usr/bin/env bash
set -euo pipefail
base=$(cd -- "$(dirname -- "$0")/../../../../.." && pwd)
repo="$base/work/innovation-research"
ref="$base/slices-inverse-generation"
e="$repo/experiments/GPU_RECON_4090"
source "$ref/.rebuild_local/activate-cpu.sh"
export MPLCONFIGDIR="$e/environment/matplotlib"
up="$ref/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
force="$ref/recovery_assets/restored/experiments/P407_P410_final_system_integration_and_thesis_freeze/runtime/nequip"
exec python -B "$e/source/p96_worker.py" "$repo" "$up" "$e" "$force"/NequIP-OAM-S-*.pth "$force"/NequIP-OAM-L-*.pth "$@"
