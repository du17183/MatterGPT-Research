source "$(dirname "$0")/runtime.sh"
test -s raw/test/generated.json
"$CP" -Bu src/eval_local.py geom >logs/p96.log 2>&1
"$CP" -Bu src/eval_local.py p0 >logs/p0.log 2>&1 &
pp=$!
"$AP" -Bu src/eval_local.py alignn >logs/alignn.log 2>&1
wait "$pp"
"$CP" -Bu src/eval_local.py metrics >logs/metrics.log 2>&1
