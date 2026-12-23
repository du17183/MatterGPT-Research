#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
started=$(date +%s)
for arm in B1 B2 B3 B4 B5 B6; do
  file="P184_independent_generation/${arm}_raw.jsonl"
  while [[ ! -f "$file" ]] || [[ $(wc -l <"$file") -lt 512 ]]; do
    if [[ -f logs/discovery.host.log ]] && grep -q '^hold_end=' logs/discovery.host.log; then
      printf 'STOP: discovery exited before %s finished\n' "$arm"
      exit 1
    fi
    if (( $(date +%s) - started > 7200 )); then printf 'STOP: timed out waiting for %s\n' "$arm"; exit 1; fi
    sleep 5
  done
  [[ -f "P184_independent_generation/p96/$arm/work/endpoint_records.json" ]] && continue
  bash src/cpu_runtime.sh "reconstruct_$arm" src/reconstruct184.py "$arm"
done
