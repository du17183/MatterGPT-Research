#!/usr/bin/env bash
# Public GitHub HTTPS fallback for the four signed weights/checksum assets and public evidence.
set -euo pipefail
[[ $# == 1 ]] || { printf 'Usage: %s <output-directory>\n' "$0" >&2; exit 2; }
mkdir -p -- "$1/assets/weights" "$1/assets/evidence"
output=$(CDPATH= cd -- "$1/assets" && pwd)
release=https://github.com/du17183/slices-inverse-generation/releases/download

download() {
  local label=$1 target=$2 file=$3
  if [[ ! -f "$target/$file" ]]; then
    wget --no-verbose --continue --timeout=40 --tries=4 \
      --output-document="$target/$file.partial" "$release/$label/$file"
    mv -- "$target/$file.partial" "$target/$file"
  fi
}

download p115-mle-weights-v1 "$output/weights" SHA256SUMS
download p115-public-archive-v1 "$output/evidence" SHA256SUMS
pids=()
for seed in 9301 9302 9303; do
  download p115-mle-weights-v1 "$output/weights" "mattergpt-p115-mle-seed$seed-step2000.pt" &
  pids+=("$!")
done
for file in historical-source-seals.tar.gz p115-generated-cifs.tar.gz; do
  download p115-public-archive-v1 "$output/evidence" "$file" &
  pids+=("$!")
done
failed=0
for pid in "${pids[@]}"; do
  wait "$pid" || failed=1
done
[[ $failed == 0 ]]
(cd -- "$output/weights" && sha256sum -c SHA256SUMS)
(cd -- "$output/evidence" && sha256sum -c SHA256SUMS)

upstream="$output/SLICES-v4.0.2"
if [[ ! -d "$upstream/.git" ]]; then
  git clone --depth 1 --single-branch --branch v4.0.2 --filter=blob:none --sparse \
    https://github.com/xiaohang007/SLICES.git "$upstream"
fi
git -C "$upstream" sparse-checkout set src/slices MatterGPT/1_train_generate MatterGPT/2_decode/workflow
revision=$(git -C "$upstream" rev-parse HEAD)
printf 'SLICES: %s\n' "$revision"
[[ "$revision" == 94ef8e079b69c37138159805e3c701b8df87a5d7 ]]
