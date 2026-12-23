#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
out="$(cd ../../.. && pwd)/outputs"
series=innovation2-continuous
for block in 01 02 03 04; do
 (cd "innovation2-batch$block"; sha256sum --quiet -c "Batch${block}_SHA256SUMS"; git fsck --no-progress --no-dangling)
done
(
 cd "$series"
 sha256sum Innovation2_*.csv Innovation2_*.md ../innovation2-batch0?/Batch0?_SHA256SUMS > Innovation2_SHA256SUMS
 sha256sum -c --quiet Innovation2_SHA256SUMS
)
name=Innovation2_Batch01-04
test ! -e "$out/$name.tar.gz"
mkdir -p "$out"
tar --exclude='*/__pycache__' --exclude='*.pyc' -cf - "$series" innovation2-batch0{1,2,3,4} |gzip -1 > "$out/$name.tar.gz"
cd "$out"
gzip -t "$name.tar.gz"
sha256sum "$name.tar.gz" >"$name.tar.gz.sha256"
sha256sum -c "$name.tar.gz.sha256"
du -sh "$name.tar.gz"
