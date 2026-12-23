#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ref="$(cd ../../../.. && pwd)/slices-inverse-generation"
source "$ref/.rebuild_local/activate-cpu.sh"
[[ -f raw/dev-verdict.json ]]
python -Bu src/verify.py >>logs/verify.log 2>&1
python -Bu src/assess.py >logs/assess.log
python -Bu src/timing.py
python -Bu src/speedproof.py
python -Bu src/report.py
python -Bu src/recap.py
python -Bu src/b2_note.py
python -Bu src/effects.py
python -Bu src/summarize.py
python -B src/explorer.py
node src/check_explorer.js
python -Bu src/global.py
python -Bu src/review.py --global-index
git add Batch04_Paired_Explorer.html src config I?? *.md *Results.csv
git -c user.name=Codex -c user.email=codex@localhost commit -qm 'Record measured performance, validation and decision'
python -Bu src/freeze.py
python -Bu src/rollup.py
sha256sum --quiet -c "Batch${PWD: -2}_SHA256SUMS"
for f in I*/SHA256SUMS; do (cd "$(dirname "$f")" && sha256sum -c SHA256SUMS --quiet); done
echo checks-ok
