#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="$(cd ../../../../outputs && pwd)"
name=${PWD##*/}
test -e raw/checked-formal-e-2.json
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/mechanisms.sha256
(cd ../../../../outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS) >logs/R2.post
cmp logs/R2.pre logs/R2.post
find raw -type l -printf '%p\t%l\n' |LC_ALL=C sort >report/references.tsv
git add src config report .gitignore
git -c user.name='I11 Research' -c user.email='local@localhost' commit -qm 'Audit matched physics, six formal delivery panels, attribution and sensitivity' || test -z "$(git status --porcelain)"
git rev-parse HEAD >logs/report.rev
find . -type f ! -path './.git/*' ! -path '*/__pycache__/*' ! -name SHA256SUMS -print0 |LC_ALL=C sort -z |xargs -0 sha256sum >SHA256SUMS
sha256sum --quiet -c SHA256SUMS
tar --exclude=.git --exclude=__pycache__ -czf "$out/Batch04-I11-factorial.tar.gz" -C .. "$name"
wc -l SHA256SUMS
cd "$out"
tar -tzf Batch04-I11-factorial.tar.gz |wc -l
sha256sum Batch04-I11-factorial.tar.gz >Batch04-I11-factorial.tar.gz.sha256
sha256sum -c Batch04-I11-factorial.tar.gz.sha256
du -h Batch04-I11-factorial.tar.gz
