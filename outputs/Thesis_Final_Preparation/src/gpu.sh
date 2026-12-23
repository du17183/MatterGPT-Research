source "$(dirname "$0")/runtime.sh"
sha256sum -c --quiet config/pre.sha256
test -f logs/cpu.ok
unset CUDA_VISIBLE_DEVICES NVIDIA_VISIBLE_DEVICES
"$GP" -Bu src/c2_replay.py gpu >>logs/inference.log 2>&1
