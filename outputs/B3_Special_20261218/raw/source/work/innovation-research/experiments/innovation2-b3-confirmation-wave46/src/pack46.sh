#!/bin/bash
source "$(dirname "$0")/base.sh"
cd "$W"
find config reports src raw env -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > W46_SHA256SUMS
sha256sum --quiet -c W46_SHA256SUMS
{ cut -c67- W46_SHA256SUMS; echo W46_SHA256SUMS; } | tar -czf W46_evidence.tar.gz -T -
sha256sum W46_evidence.tar.gz > W46_evidence.tar.gz.sha256
python3 -B - <<'PY'
import tarfile,hashlib,pathlib
p=pathlib.Path('W46_SHA256SUMS')
expected={s[66:]:s[:64] for s in p.read_text().splitlines()}
expected[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
with tarfile.open('W46_evidence.tar.gz','r:gz') as t:
    for m in t:
        assert m.isreg() and hashlib.sha256(t.extractfile(m).read()).hexdigest()==expected.pop(m.name),m.name
assert not expected
print("Archive re-read OK")
PY
wc -l W46_SHA256SUMS
ls -lh W46_evidence.tar.gz
