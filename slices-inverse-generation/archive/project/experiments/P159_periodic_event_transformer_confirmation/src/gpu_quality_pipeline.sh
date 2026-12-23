#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
stage=$1
bash src/evaluate_stage.sh "$stage"
