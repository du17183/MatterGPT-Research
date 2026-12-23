#!/bin/bash
set -eo pipefail
B="$PWD"; D="$B-fix"; test ! -e "$D"
mkdir -p "$D"/{src,raw,logs}
cp -r config "$D"/
cp src/*py "$D/src/"
cp raw/{inputs.pt,features.json,screening?.json} "$D/raw/"
for k in I??; do mkdir -p "$D/$k";cp "$k"/algorithm.py "$D/$k"/; done
for n in I17 I18; do cp "correction/$n/algorithm.py" "$D/$n/"; done
for q in screen screen2;do
 mkdir -p "$D/raw/$q"
 for f in raw/$q/{six,mle,I??}; do
  case "$f" in */I17|*/I18) continue;; esac
  cp -r "$f" "$D/raw/$q/"
 done
done
for f in raw/*-cuda.json; do case "$f" in *I17*|*I18*)continue;; esac; cp "$f" "$D/raw/"; done
cd "$D"
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
export MPLCONFIGDIR="$D/raw/mpl" PYTHONPATH="$D/src:${PYTHONPATH:-}"
python -B -c "import fit;fit.main('cpu',['I17','I18'])"|tee logs/cpu.log
unset NVIDIA_VISIBLE_DEVICES CUDA_VISIBLE_DEVICES
py="$ref/.venv-gpu/bin/python"
"$py" -B -c "import fit;fit.main('cuda',['I17','I18'])"|tee logs/fit.log
for k in 0 1; do "$py" -Bu src/screen.py "$k" |tee "logs/screen$k.log"; done
python -Bu src/plan.py|tee logs/plan.log
mkdir -p "$B"/correction/raw
cp -r logs "$B/correction/"
cp config/selected.json "$B/correction/"
cp -r raw/{screen,screen2,screening?.json,scores.json,I17*,I18*} "$B/correction/raw/"

