#!/usr/bin/env bash
set -euo pipefail
root="${1:?workspace path}"
shift
ref="$root/slices-inverse-generation"
repo="$root/work/innovation-research"
exp="$repo/experiments/innovation_discovery_4090"
source "$ref/.rebuild_local/activate-cpu.sh"
upstream="$ref/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
force="$ref/recovery_assets/restored/experiments/P407_P410_final_system_integration_and_thesis_freeze/runtime/nequip"
exec python -B "$exp/scripts/run_p96.py" "$repo" "$upstream" "$exp" "$force"/NequIP-OAM-S-*.pth "$force"/NequIP-OAM-L-*.pth "$@"
