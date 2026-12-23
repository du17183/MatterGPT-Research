set -euo pipefail
mkdir -p build
flags=(-std=c++17 -O3 -mpopcnt -fPIC -shared -Wall -Wl,-Bsymbolic)
g++ "${flags[@]}" ref/ref.cpp -o build/oracle.so
sed 's@../ref/enum.cpp@../ref/key.cpp@' src/fixed.cpp >build/fixedkey.cpp
g++ "${flags[@]}" build/fixedkey.cpp -o build/fixed.so
g++ "${flags[@]}" src/run.cpp -o build/run.so
g++ "${flags[@]}" -DCOUNT src/run.cpp -o build/count.so
