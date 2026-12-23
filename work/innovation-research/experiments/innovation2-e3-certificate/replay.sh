#!/usr/bin/env bash
set -euo pipefail
origin=$(cd -- "$(dirname -- "$0")" && pwd)
cd "$origin"
sha256sum -c --quiet SHA256SUMS
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES=''
tmp=$(mktemp -d)
echo "Fresh replay $tmp"
cp -r src config raw "$tmp/"
cd "$tmp"
mkdir results logs
export CERT_LIB="$tmp/libscreen.so" MPLCONFIGDIR="$tmp/mpl"
g++ -O3 -ffp-contract=off -fPIC -shared -std=c++17 src/filter.cpp -o "$CERT_LIB"
python -B src/domain.py
check_only() {
 cp -r "$origin/results/." results/
 python -B src/check.py
 python -B src/stress.py
 cmp results/stress.csv "$origin/results/stress.csv"
 for s in b14 q01;do cmp "results/${s}_extra.csv" "$origin/results/${s}_extra.csv";done
 echo 'PASS - archived measurements verified and all reduction/stress tests regenerated'
}
if [[ ${1:-check} == check ]];then check_only;exit 0;fi
[[ $1 == full ]]
# Retain the original decision, never open new validation data in the reproduction script.
for s in b14 q01;do
 python -B src/upper.py "$s"|tee "logs/upper_$s.log"
 cmp "results/${s}_expected.csv" "$origin/results/${s}_expected.csv"
done
sha256sum config/metric_plan.json src/metric_upper.py results/{b14,q01}_{expected.csv,upper.csv,upper.json} >config/metric.sha256
python -B src/metric_upper.py|tee logs/metric_upper.log
python -B src/stress.py|tee logs/stress.log
cmp results/stress.csv "$origin/results/stress.csv"
sha256sum src/{paths.py,filter.cpp,stress.py,bench.py} config/metric.sha256 results/stress.csv >config/locked.sha256
for s in b14 q01;do
 python -B src/bench.py "$s"|tee "logs/bench_$s.log"
done
python -B src/check.py|tee logs/check.log
echo 'PASS. Durations and resampled intervals depend on the machine. All directional states reproduced.'
