#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="$(cd ../../../../outputs && pwd)"
name=${PWD##*/}
file=W48-I11.tar.gz
test -e raw/transfer.json
test -e report/W48E_Review_and_Decision.md
test ! -e "$out/$file"
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/inputs.sha256
(cd ../../../../outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS) >logs/R2.post
cmp logs/R2.pre logs/R2.post
find raw -type l -printf '%p\t%l\n' |LC_ALL=C sort >report/references.tsv
python3 -B src/verify_report.py
git add src config report .gitignore
git -c user.name='W48 Research' -c user.email='local@localhost' commit -qm 'W48 compound comparisons, release clocks, workload transfer, scope and decision' || test -z "$(git status --porcelain)"
git rev-parse HEAD >logs/report.rev
find . -type f ! -path './.git/*' ! -path '*/__pycache__/*' ! -name SHA256SUMS -print0 |LC_ALL=C sort -z |xargs -0 sha256sum >SHA256SUMS
sha256sum --quiet -c SHA256SUMS
tar --hard-dereference --exclude=.git --exclude=__pycache__ -czf "$out/$file" -C .. "$name"
python3 -B src/check_archive.py "$out/$file"
cd "$out"
sha256sum "$file" >"$file.sha256"
sha256sum -c "$file.sha256"
du -h "$file"
