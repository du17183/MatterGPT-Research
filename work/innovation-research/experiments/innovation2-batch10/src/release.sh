#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="$(cd ../../../../outputs && pwd)"
name=${PWD##*/}
file=Innovation2_Batch10.tar.gz
test ! -e "$out/$file"
for p in config/{pre,run,archived}.sha256 history/qseries.sha256; do sha256sum --quiet -c "$p"; done
(cd ../../../../outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS) |cmp - logs/R2.post
for d in I??; do
 (cd "$d"; sha256sum algorithm.py config.json README.md record.json run.py test.py run.log >SHA256SUMS; sha256sum -c --quiet SHA256SUMS)
done
find raw -type l -printf '%p\t%l\n' |LC_ALL=C sort >report/references.tsv
printf '\nBatch10_SHA256SUMS\nreport/Batch10.bundle\n' >>.gitignore
git add src config .gitignore history report *.md Batch10_Experiment_Results.csv I??
git -c user.name='Local research' -c user.email='local@localhost' commit -qm 'Batch10: twenty internal backbone mechanisms, paired cold-start receipts and development decision' || test -z "$(git status --porcelain)"
git rev-parse HEAD > logs/report.rev
git bundle create report/Batch10.bundle --all
git bundle verify report/Batch10.bundle
find . -type f ! -path './.git/*' ! -path '*/__pycache__/*' ! -name Batch10_SHA256SUMS -print0 |LC_ALL=C sort -z |xargs -0 sha256sum >Batch10_SHA256SUMS
sha256sum --quiet -c Batch10_SHA256SUMS
tar --hard-dereference --exclude=.git --exclude=__pycache__ -czf "$out/$file" -C .. "$name"
python3 -B src/check_archive.py "$out/$file"
cd "$out"
sha256sum "$file" >"$file.sha256"
sha256sum -c "$file.sha256"
ls -lh "$file"

