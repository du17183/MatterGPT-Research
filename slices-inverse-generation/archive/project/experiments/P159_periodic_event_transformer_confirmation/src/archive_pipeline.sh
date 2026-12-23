#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for d in ../P147_P153_next_generation_algorithm_discovery ../P154_P158_high_potential_refinement; do
    (cd "$d" && sha256sum -c --quiet SHA256SUMS && wc -l SHA256SUMS)
done > logs/past_after_sha.txt
sha256sum -c manifests/prereg.sha256 manifests/cpu_quality_scope.sha256 manifests/cpu_diagnostic_dispatch_addendum.sha256 manifests/cpu_diagnostic_parallel_receipt.sha256 manifests/implementation_accounting_note.sha256
bash src/runtime.sh final_audit_resume src/archive159.py
test -s manifests/P159_Delivery_Validation.json
for dir in P159[A-I]_*; do
    (cd "$dir" && test ! -e SHA256SUMS && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS)
done
test ! -e SHA256SUMS
find . -type f ! -path './SHA256SUMS' -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS
sha256sum -c --quiet SHA256SUMS
wc -l SHA256SUMS
