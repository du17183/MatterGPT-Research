#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for d in I{05..20}; do
  test -s "$d/result.json"
done
test -s I07/independent_first_step/result.json
python3 src/archive.py
for d in I{05..20}; do
  (
    cd "$d"
    find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
    sha256sum --quiet -c SHA256SUMS
  )
done
(
  cd ../P122_20_algorithm_discovery
  sha256sum P122_20_Directions_Registry_v3.csv > P122_Registry_v3_SHA256SUMS
  sha256sum --quiet -c P122_SHA256SUMS P122_Registry_v2_SHA256SUMS P122_Registry_v3_SHA256SUMS
)
{
  python3 src/verify_delivery.py
  sha256sum -c manifests/prereg.sha256 manifests/panels.sha256 manifests/physical_prereg.sha256 manifests/optimizer_prereg.sha256 manifests/optimizer_panel.sha256 manifests/i13_execution_addendum.sha256 manifests/p133_subprotocols.sha256
  sha256sum --quiet -c manifests/frozen_inputs.sha256
} >logs/final_verification.log
find . -type f ! -path './SHA256SUMS' ! -path './logs/mplcache/*' ! -path './logs/cache/*' ! -path './logs/native_workers/*' ! -path './logs/optimizer_workers/*' ! -path '*/__pycache__/*' -print0 |
  sort -z | xargs -0 sha256sum > SHA256SUMS
sha256sum --quiet -c SHA256SUMS
cat logs/final_verification.log
