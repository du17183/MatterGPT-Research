set -euo pipefail
source env.sh
flags=(-std=c++17 -O3 -mpopcnt -fPIC -shared -Wl,-Bsymbolic -Wall)
g++ "${flags[@]}" ref/enum.cpp -o build/elapsed.so
g++ "${flags[@]}" -DMEASURE ref/enum.cpp -o build/measure.so
g++ "${flags[@]}" ref/diag.cpp -o build/diag.so
g++ "${flags[@]}" ref/ref.cpp -o build/ref.so
bash src/make.sh
"$PY" src/keyjoin.py
"$PY" src/local.py
"$PY" src/factor.py

