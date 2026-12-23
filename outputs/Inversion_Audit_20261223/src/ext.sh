set -eu
source env.sh
"$PY" src/falsify.py inputs external >logs/input_ext.log 2>&1
for kind in base extra;do
 "$PY" src/falsify.py features external "$kind" >logs/fe_ext_$kind.log 2>&1
 "$PY" src/falsify.py eval external "$kind" >logs/eval_ext_$kind.log 2>&1
done
