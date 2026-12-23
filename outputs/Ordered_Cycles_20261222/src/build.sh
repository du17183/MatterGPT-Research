set -euo pipefail
source env.sh
g++ --version
opts=(-std=c++17 -O3 -mpopcnt -fPIC -shared -Wl,-Bsymbolic -Wall)
g++ "${opts[@]}" src/enum.cpp -o build/elapsed.so
g++ "${opts[@]}" -DMEASURE src/enum.cpp -o build/measure.so
g++ "${opts[@]}" src/ref.cpp -o build/ref.so

