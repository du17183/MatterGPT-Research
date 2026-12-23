set -euo pipefail
: "${PY:=python3}"
root=$(pwd)
tmp=$(mktemp -d)
trap 'rm -f "$tmp/raw"; find "$tmp/results" -type f -name "*.csv" -delete; rmdir "$tmp/results" "$tmp"' EXIT
ln -s "$root/raw" "$tmp/raw"
mkdir "$tmp/results"
cd "$tmp"
for part in old new;do "$PY" -B "$root/src/stats.py" "$part" >/dev/null;done
for part in pack new;do "$PY" -B "$root/src/summarize.py" "$part" >/dev/null;done
for f in results/*.csv;do cmp "$f" "$root/$f";done
echo STATISTICS_REPLAY_OK
