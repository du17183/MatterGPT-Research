set -eu
gcc -O2 -shared -fPIC src/pc.c -ldl -o build/pc.so
g++ -std=c++17 -O3 -fPIC -shared src/shim.cpp -o build/watch.so
g++ -std=c++17 -O3 -mpopcnt -fPIC -DEXPERIMENT -shared src/shim.cpp -o build/rings.so
