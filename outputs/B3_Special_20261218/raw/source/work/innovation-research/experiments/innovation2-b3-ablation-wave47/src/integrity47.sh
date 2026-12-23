#!/bin/bash
source "$(dirname "$0")/base.sh"
cd "$ROOT"
x=work/innovation-research/experiments
old="$x/innovation2-b3-baselines-wave44"
r=slices-inverse-generation
git -C "$r" rev-parse HEAD
git -C "$r" status --porcelain
(cd "$old"; sha256sum --quiet -c W44_SHA256SUMS)
prev="$x/innovation2-b3-reuse-wave45"
(cd "$prev"; sha256sum --quiet -c W45_SHA256SUMS)
prior="$x/innovation2-b3-confirmation-wave46"
(cd "$prior"; sha256sum --quiet -c W46_SHA256SUMS)
cmp "$prior/W46_SHA256SUMS" "$W/config/W46_SHA256SUMS"
sha256sum -c "$W/config/history.sha256"
cmp "$r"/archive/project/experiments/P401*/src/reverse_reduce.c "$W/src/reverse_reduce.c"
cmp "$r"/archive/project/experiments/P348*/src/batch_reduce.c "$W/src/batch_reduce.c"
(cd "$W"; sha256sum -c config/secondary.sha256 config/prior-control.sha256)
test -z "$(git -C "$r" status --porcelain)"
sha256sum --quiet -c "$W/config/external.sha256"
sha256sum -c "$x"/innovation2-pretrained-edit-wave42/config/*.sha256
(cd outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS)
"$ROOT/work/uv-bootstrap/uv-x86_64-unknown-linux-gnu/uv" pip freeze --python "$old/env/E1/bin/python" > "$W/env/verified-E1.txt"
cmp "$old/env/freeze-E1.txt" "$W/env/verified-E1.txt"
"$ROOT/work/uv-bootstrap/uv-x86_64-unknown-linux-gnu/uv" pip freeze --python "$r/.venv-rebuild/bin/python" > "$W/env/production-after.txt"
cmp "$old/env/production.txt" "$W/env/production-after.txt"
{ lscpu; lscpu -e=CPU,CORE,MAXMHZ; head -4 /proc/meminfo; gcc --version; } > "$W/env/live-machine.txt"
echo "W44, W45, W46, frozen inputs, R2, E1 and production lock OK"
