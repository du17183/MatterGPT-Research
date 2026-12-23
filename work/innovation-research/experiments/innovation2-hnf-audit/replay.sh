#!/usr/bin/env bash
set -euo pipefail
origin=$(cd -- "$(dirname -- "$0")" && pwd)
cd "$origin"
sha256sum --quiet -c SHA256SUMS
mode=${1:-check}
[[ "$mode" == check || "$mode" == deep || "$mode" == full ]]
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
tmp=$(mktemp -d)
echo "Replay $mode in $tmp"
cp -a parent config raw src "$tmp"/
cd "$tmp"
mkdir logs
if [[ "$mode" == full ]];then mkdir results;else cp -a "$origin/results" .;fi
export CERT_LIB="$tmp/libcore.so" MPLCONFIGDIR="$tmp/mpl"
g++ -O3 -std=c++17 -fPIC -shared -ffp-contract=off parent/filter.cpp src/core.cpp -o "$CERT_LIB"
if [[ "$mode" != check ]];then
 python -B src/refs.py b14 q01 b15 ext |tee logs/refs.log
 sha256sum --quiet -c config/protocol.sha256
 python -B src/diagnostic.py b14 q01 b15 ext |tee logs/validation.log
 for stage in b14 q01 b15 ext;do cmp "results/${stage}_operations.csv" "$origin/results/${stage}_operations.csv";done
 cmp results/synthetic.csv "$origin/results/synthetic.csv"
fi
python -B src/stress.py |tee logs/stress.log
cmp results/stress.csv "$origin/results/stress.csv"
if [[ "$mode" == full ]];then
 python -B src/bench.py b14 q01 b15 ext |tee logs/primary.log
 python -B src/bypass.py b14 q01 b15 |tee logs/bypass.log
 python -B src/bridge.py b14 q01 b15 |tee logs/bridge.log
 python -B src/confirm.py |tee logs/serial.log
 python -B src/kernel_cost.py |tee logs/kernel.log
fi
python -B src/stats.py |tee logs/stats.log
python -B src/extras.py serial |tee logs/extra.log
python -B src/check.py |tee logs/check.log
if [[ "$mode" != full ]];then
 for f in aggregate.json contrasts.csv factorial.csv timing.csv interventions.csv work_units.csv library.csv shapley_ci.csv warm_deltas.csv fallback_groups.csv serial/aggregate.json serial/contrasts.csv serial/timing.csv; do
  cmp "results/$f" "$origin/results/$f"
 done
fi
echo "Reproduction completed in $tmp"
