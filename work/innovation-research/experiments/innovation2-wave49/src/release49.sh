#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="$(cd ../../../../outputs && pwd)"
name=${PWD##*/}
file=W49A-I11.tar.gz
test -e raw/effects.json
test -e report/W49A_Decision.md
test ! -e "$out/$file"
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/inputs.sha256
(cd ../../../../outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS) >logs/R2.post
cmp logs/R2.pre logs/R2.post
find raw -type l -printf '%p\t%l\n' |LC_ALL=C sort >report/references.tsv
python3 -B src/verify49.py
git add src config report .gitignore
git -c user.name='W49 Research' -c user.email='local@localhost' commit -qm 'W49-A factorial analysis, release checks and interpretation' || test -z "$(git status --porcelain)"
git rev-parse HEAD >logs/report.rev
find . -type f ! -path './.git/*' ! -path '*/__pycache__/*' ! -name SHA256SUMS -print0 |LC_ALL=C sort -z |xargs -0 sha256sum >SHA256SUMS
sha256sum --quiet -c SHA256SUMS
tar --hard-dereference --exclude=.git --exclude=__pycache__ -czf "$out/$file" -C .. "$name"
python3 -B src/check_archive.py "$out/$file"
cd "$out"
sha256sum "$file" >"$file.sha256"
sha256sum -c "$file.sha256"
du -h "$file"
