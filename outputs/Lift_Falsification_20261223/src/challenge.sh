set -euo pipefail
"$PY" src/challenge_build.py
g++ -std=c++17 -O3 -mpopcnt -fPIC -shared -Wall -Wl,-Bsymbolic src/challenge.cpp -o build/challenge.so
