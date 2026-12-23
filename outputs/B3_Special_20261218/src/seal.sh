source "$(dirname "$0")/env.sh"
test ! -e raw/trial
{ uname -a; lscpu; "$PY" -c 'import sys,torch,numpy,scipy;print(sys.version,torch.__version__,numpy.__version__,scipy.__version__)'; } >config/machine.txt
sha256sum src/{bench,plan,imports,watch}.py src/env.sh config/{exclusion,order,roster}.json config/{machine.txt,plan.md} "$W47"/src/*.py "$W47"/env/strict/build/*.so "$P"/P401*/src/*.py "$P"/P348*/src/{derivatives.py,batch_reduce.c} >config/before.sha256
sha256sum -c --quiet config/before.sha256
