source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
export UP=$X/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2
export SLICES_MODEL_CACHE=$T/build/nequip DGLBACKEND=pytorch DGLDEFAULTDIR=$T/build/dgl TORCH_HOME=$T/build/torch HF_HUB_OFFLINE=1 CUDA_CACHE_PATH=$T/build/cuda NEQUIP_CACHE_DIR=$T/build/q SLICES_DEVICE=cpu
export PYTHONPATH="$T/src:$(echo "$A"/P43_*/scripts):$(echo "$A"/P108_*)"
for i in 116 115 113 112 111 110 109 108 38 107 104 101 103 97 93 92 88 87 86 85 82 81 79 77 26 30 28 27 45 46 43 42 41 39 40 32 20 19 18 17 16 96 95 75 74 53 73 65 76 76X; do for d in "$A"/P${i}_*/src;do [ ! -d "$d" ] || PYTHONPATH="$PYTHONPATH:$d";done;done
export PYTHONPATH="$PYTHONPATH:$X/archive/project/p15_20261122/src:$UP/src:$UP/MatterGPT/1_train_generate:$(echo "$X"/archive/early/*_p10/src)"
export LD_LIBRARY_PATH="$R/work/gcc-bootstrap/tool/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
mkdir -p "$SLICES_MODEL_CACHE" "$DGLDEFAULTDIR" "$TORCH_HOME" "$CUDA_CACHE_PATH"
export GP=$X/.venv-gpu/bin/python CP=$X/.venv-rebuild/bin/python AP=$X/.venv-alignn/bin/python
export CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES=""
