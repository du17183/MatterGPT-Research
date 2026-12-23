#!/usr/bin/env bash
set -euo pipefail
if test "$#" -ne 1; then
  echo "usage: restore_frozen_assets.sh new_asset_directory" >&2
  exit 2
fi
mkdir "$1"
out=$(cd "$1" && pwd)
mkdir "$out/weights" "$out/evidence"
repo=du17183/slices-inverse-generation
gh release download p115-mle-weights-v1 --repo "$repo" --dir "$out/weights"
(cd "$out/weights" && sha256sum -c SHA256SUMS)
gh release download p115-public-archive-v1 --repo "$repo" --dir "$out/evidence"
(cd "$out/evidence" && sha256sum -c SHA256SUMS)
git clone --depth 1 --single-branch --branch v4.0.2 --filter=blob:none --sparse \
 https://github.com/xiaohang007/SLICES.git "$out/SLICES-v4.0.2"
git -C "$out/SLICES-v4.0.2" sparse-checkout set src/slices MatterGPT/1_train_generate MatterGPT/2_decode/workflow
test "$(git -C "$out/SLICES-v4.0.2" rev-parse HEAD)" = 94ef8e079b69c37138159805e3c701b8df87a5d7
