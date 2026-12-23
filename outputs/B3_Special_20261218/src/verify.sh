source "$(dirname "$0")/env.sh"
mkdir -p raw/W43
for w in "$W43" "$W44" "$W45" "$W46" "$W47"; do (cd "$w";wc -l W*SUMS;sha256sum -c --quiet W*SUMS); done
(cd "$root/outputs/thesis-r2";sha256sum -c RELEASE_SHA256SUMS)
export W43_RESULTS="$D/raw/W43" PYTHONPATH="$W43/src"
"$PY" -c 'from audit_archive import paired,mechanism;paired();mechanism()'
for i in raw/W43/*;do cmp "$i" "$W43/raw/${i##*/}";done
