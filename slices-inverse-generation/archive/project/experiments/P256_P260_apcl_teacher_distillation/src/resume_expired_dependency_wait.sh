#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
until [[ -s data/apcl/discovery/metric_receipt.json ]] || ! kill -0 "$1" 2>/dev/null; do sleep 5; done
if [[ ! -s data/apcl/discovery/metric_receipt.json ]]; then
  printf 'APCL upstream exited before metrics, inspect logs\n'
  exit 1
fi
while kill -0 "$2" 2>/dev/null && [[ ! -e logs/statistics_apcl.resources.txt ]]; do sleep 3; done
if [[ ! -e logs/statistics_apcl.resources.txt ]]; then
  printf 'Fallback dependency watchdog expired before upstream metrics; resuming through the original script.\n'
  bash src/run_fallback.sh &
  fallback=$!
else
  fallback=
fi
while kill -0 "$3" 2>/dev/null && [[ ! -e logs/response_generate.resources.txt ]]; do sleep 3; done
if [[ ! -e logs/response_generate.resources.txt ]]; then
  printf 'Response dependency watchdog expired before upstream metrics; resuming through the original script.\n'
  bash src/run_response.sh &
  resp=$!
else
  resp=
fi
if [[ "$fallback" ]]; then wait "$fallback"; fi
if [[ "$resp" ]]; then wait "$resp"; fi
