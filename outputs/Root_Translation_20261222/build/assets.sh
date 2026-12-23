set -euo pipefail
source env.sh
export D="$Z" H="$R/outputs/Thesis_Phase2_20261222" B="$R/outputs/B3_Special_20261218" T="$R/outputs/Thesis_Final_Preparation"
export A=$X/archive/project/experiments UP=$X/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2
export W47=$(echo "$E"/innovation2-*-wave47)
export PYTHONPATH=$P/src:$H/src:$E/N14_deep_4090/source
export DGLBACKEND=pytorch DGLDEFAULTDIR="$D/build/dgl" TORCH_HOME="$D/build/torch" SLICES_MODEL_CACHE="$D/build/nequip" MPLCONFIGDIR="$D/build/mpl" XDG_CACHE_HOME="$D/build/cache"
export SLICES_DEVICE=cpu HF_HUB_OFFLINE=1 W44_KERNEL=strict SHIM=watch.so
mkdir -p build/{nequip,dgl,torch,mpl,cache} data/abi
g++ -std=c++17 -O3 -fPIC -shared "$P/src/shim.cpp" -o build/watch.so
sha256sum --quiet -c config/model.lock
if [ ! -f config/roster.json ];then taskset -c 4 "$PY" -Bu src/draw.py; fi
sha256sum config/roster.json >config/roster.lock
GFORTRAN_UNBUFFERED_ALL=y taskset -c 4 "$PY" -Bu build/collect.py

