set -eu
source scripts/env.sh
for seed in 9301 9302 9303; do for arm in A00 A10 A01 A11; do echo "$seed $arm";done;done|xargs -P 6 -n2 "$GP" -Bu scripts/ablate.py
"$GP" -Bu scripts/ablate.py join
"$CP" -Bu scripts/eval_local.py geom >logs/geom 2>&1
"$CP" -Bu scripts/eval_local.py p0 >logs/p0 2>&1 &
pp=$!
"$AP" -Bu scripts/eval_local.py alignn >logs/alignn 2>&1
wait "$pp"
"$CP" -Bu scripts/eval_local.py metrics >logs/metrics 2>&1
