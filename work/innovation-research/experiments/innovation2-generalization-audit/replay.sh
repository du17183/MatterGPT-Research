#!/usr/bin/env bash
# Run under the CPU-only Python environment. Never overwrite the recorded audit.
set -euo pipefail
orig=$(cd -- "$(dirname -- "$0")" && pwd)
exp=${1:-$(dirname -- "$orig")}
exp=$(cd "$exp" && pwd)
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES=''
scratch=$(mktemp -d)
echo "Fresh work directory $scratch"
export MPLCONFIGDIR="$scratch/mpl"
cd "$exp"
sha256sum --quiet -c "$orig/raw/input.sha256"
for d in innovation2-q09 innovation2-q01-oracle innovation2-batch12 innovation2-batch14 innovation2-batch15 innovation2-batch16;do ln -s "$exp/$d" "$scratch/$d"; done
mkdir -p "$scratch/replay/raw" "$scratch/replay/results" "$scratch/replay/logs"
cp -r "$orig"/{src,config} "$scratch/replay/"
cd "$scratch/replay"
run_replay_step() { local name=$1; shift; python -B "src/$name.py" "$@" 2>&1 | tee "logs/$name${1:-}.log"; }
run_replay_step sources
run_replay_step source_check
run_replay_step predict
# Compare plans excluding runtime timing fields, then seal the scratch files.
python -B - "$orig" <<'PY'
import json,sys,pathlib
def clean(path):
 data=json.loads(path.read_text())
 for r in data:
  for f in ['direct_ms','dp_ms']:del r[f]
 return data
p=pathlib.Path('results/proposals.json')
assert clean(p)==clean(pathlib.Path(sys.argv[1])/p)
PY
sha256sum config/plan.json src/common.py src/sources.py src/predict.py raw/queries.json raw/templates.json raw/chemical_cost.json results/proposals.json >config/pre_evaluation.sha256
run_replay_step match
run_replay_step first_stats
run_replay_step panel
run_replay_step acquire
run_replay_step external shortlist
run_replay_step external score
run_replay_step external_stats
run_replay_step certificate
run_replay_step transfer shortlist
run_replay_step transfer score
run_replay_step transfer_stats
run_replay_step attribution
run_replay_step validate
for p in results/*; do
 case "$p" in results/proposals.json|results/support.csv) continue;; esac
 cmp "$p" "$orig/$p"
done
echo 'REPLAY PASS. Timing fields excluded. Prediction assignments, matches and statistical outputs verified.'
