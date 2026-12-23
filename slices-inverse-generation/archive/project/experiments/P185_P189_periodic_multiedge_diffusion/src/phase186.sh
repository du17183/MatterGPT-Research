#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
card=$1
shift
sha256sum -c data/P186_CPU_RELEASE
for arm in "$@"; do
    bash src/lease189.sh "$card" "train_$arm" 3540 "src/train189.py" "$arm" --limit 3450
done
