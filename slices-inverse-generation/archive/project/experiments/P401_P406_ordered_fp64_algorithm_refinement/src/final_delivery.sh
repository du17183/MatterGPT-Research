#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
test -s manifests/p405_summary.json
sha256sum -c --quiet manifests/prereg.sha256
sha256sum -c --quiet manifests/inputs.sha256
sha256sum -c --quiet manifests/runtime_code.sha256
sha256sum -c --quiet manifests/corrected_counter.sha256
bash src/env.sh src/finalize.py
bash src/env.sh src/accounting_report.py
bash src/env.sh src/performance_distribution.py
bash src/env.sh src/geometry_audit.py
bash src/env.sh src/seal_review.py
