#!/usr/bin/env bash
# Read only with respect to the measured run. No CUDA and no B3.
set -eo pipefail
cd "$(dirname "$0")/.."
base=$PWD
sha256sum --quiet -c config/{frozen,before_training,checkpoints,live}.sha256
python3 -B src/validate.py
dest=$(mktemp -d ../replay-b14-XXXXXXXX)
dest=$(realpath "$dest")
echo "$dest"
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
export MPLCONFIGDIR="$dest/mpl" CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cp -r src config "$dest/"
for sub in data raw models; do ln -s "$base/$sub" "$dest/$sub"; done
cd "$dest"
python -B src/evaluate.py
python -B src/replay.py
python -B src/diagnose.py
python -B src/subgroups.py
for path in "$base"/results/*; do
 case "$path" in */external_links.csv) continue;; esac
 cmp "$path" "results/$(basename "$path")"
done
echo "CPU comparisons PASS"
