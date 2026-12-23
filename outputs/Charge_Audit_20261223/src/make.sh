set -euo pipefail
source env.sh
for name in tap cpu;do g++ -std=c++17 -O3 -fPIC -shared src/$name.cpp -o build/$name.so;done
