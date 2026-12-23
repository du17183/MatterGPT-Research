#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
base="$PWD"
texpath=$(dirname "$(command -v xelatex)")
testdir=$(mktemp -d /tmp/r3-thesis.XXXXXXXX)
echo "Unpacking into $testdir"
test_one(){
 local kind="$1" dir="$testdir/$1"
 mkdir -p "$dir"
 python3 -m zipfile -e "$base/thesis_revision3_$kind.zip" "$dir"
 (
 cd "$dir"
 sha256sum --quiet -c SHA256SUMS
 echo "$kind embedded SHA256SUMS passed"
 if test "$kind" = complete;then
    python3 scripts/verify_release.py
    mv thesis_revision3.pdf orig.pdf
 fi
 mkdir -p home imgs texcache
 env -i PATH="$texpath:/usr/bin:/bin" HOME="$dir/home" LANG=C.UTF-8 TEXMFVAR="$dir/texcache" bash compile.sh
 pdftotext -layout thesis_revision3.pdf local.txt
 cmp local.txt "$base/logs/final.txt"
 sha256sum local.txt
 echo "$kind text matches"
 pdftoppm -scale-to 550 -png thesis_revision3.pdf imgs/p
 test "$(find imgs -name 'p-*.png'|wc -l)" = 111
 for p in imgs/p-*.png;do cmp "$p" "$base/tmp/pdf/$(basename "$p")";done
 echo "$kind 111 page previews match"
 grep -E 'Overfull|undefined|Warning|Missing character' logs/typeset3.log |cut -c1-110 || true
 )
}
mkdir -p tmp/pdf
pdftoppm -scale-to 550 -png thesis_revision3.pdf tmp/pdf/p
test_one latex >"$testdir/latex.log" 2>&1 &
pid1=$!
test_one complete >"$testdir/complete.log" 2>&1 &
pid2=$!
status=0
wait "$pid1" || status=1
wait "$pid2" || status=1
cat "$testdir/latex.log" "$testdir/complete.log"
exit "$status"
