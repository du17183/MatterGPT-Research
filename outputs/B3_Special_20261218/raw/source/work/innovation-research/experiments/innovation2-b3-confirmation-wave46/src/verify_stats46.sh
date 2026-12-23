#!/bin/bash
source "$(dirname "$0")/base.sh"
cd "$W"
sha256sum raw/stats/* reports/{W46_Tables.md,W46_effects.png} >raw/statistics.sha256
for script in analyze46.py crosscheck46.py diagnostics46.py decompose46.py match46.py tables46.py figure46.py
do
  bash src/run45.sh "$script"
done
sha256sum -c raw/statistics.sha256
