#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
test -s logs/final_validation.log
rg -q '^PASS 26 named reports' logs/final_validation.log
find . -type f ! -name SHA256SUMS ! -name SHA256SUMS.partial -print0 |
    LC_ALL=C sort -z |
    xargs -0 -r sha256sum > SHA256SUMS.partial
mv SHA256SUMS.partial SHA256SUMS
sha256sum --quiet -c SHA256SUMS
wc -l SHA256SUMS
