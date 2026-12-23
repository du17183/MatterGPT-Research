#!/bin/bash
source "$(dirname "$0")/env.sh"
arc=Thesis_Phase1_20261218.tar.gz
"$PY" -Bu src/check_delivery.py > logs/delivery.log
"$PY" -Bu src/verify.py > logs/portable.log
"$PY" -Bu raw/P115/scripts/replay_p115.py > logs/p115_portable.log
sha256sum -c config/pre.sha256 >logs/config_final.log
find . -mindepth 1 \( -path ./build -o -name 'Thesis_SHA256SUMS' -o -path "./$arc" -o -path "./$arc.sha256" \) -prune -o -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > Thesis_SHA256SUMS
sha256sum -c --quiet Thesis_SHA256SUMS
echo 'Payload checked';wc -l Thesis_SHA256SUMS
tar --exclude='./build' --exclude="./$arc" --exclude="./$arc.sha256" -cf - . | gzip -1 > "build/$arc"
mv "build/$arc" .
sha256sum "$arc" >"$arc.sha256"
sha256sum -c "$arc.sha256"
mkdir -p build
dest=$(mktemp -d "$T/build/unpack.XXXXXXXX")
cd "$dest"
tar -xzf "$T/$arc"
sha256sum --quiet -c Thesis_SHA256SUMS
echo "Verified all archive entries"
"$PY" -Bu src/verify.py
"$PY" -Bu raw/P115/scripts/replay_p115.py | tail -2
mkdir -p build
tar -xzf raw/B3_Special_20261218.tar.gz -C build
(cd build/B3_Special_20261218;sha256sum -c --quiet B3_SHA256SUMS;bash src/offline.sh)
echo "EXTRACTED_AND_REPLAYED_OK"
du -h "$T/$arc"
