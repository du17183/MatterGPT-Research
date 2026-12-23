#!/bin/bash
source "$(dirname "$0")/base.sh"
cd "$ROOT"
r=slices-inverse-generation
x=work/innovation-research/experiments
uv="$ROOT/work/uv-bootstrap/uv-x86_64-unknown-linux-gnu/uv"
for e in E0 E1 Eorig;do
  "$uv" pip freeze --python "$W/env/$e/bin/python" > "$W/env/freeze-$e.txt"
  "$uv" pip check --python "$W/env/$e/bin/python" > "$W/env/check-$e.txt" 2>&1 || cat "$W/env/check-$e.txt"
done
"$uv" pip freeze --python "$r/.venv-rebuild/bin/python" > "$W/env/production-after.txt"
cmp "$W/env/production.txt" "$W/env/production-after.txt"
cmp "$W/env/freeze-Eorig.txt" "$W/env/production-after.txt"
diff -U0 "$W/env/freeze-E0.txt" "$W/env/freeze-E1.txt" > "$W/env/versions.diff" || test $? -eq 1
{ uname -a; lscpu; lscpu -e=CPU,CORE,MAXMHZ; head -4 /proc/meminfo; gcc --version; command -v gcc; "$uv" --version; ulimit -a; } > "$W/env/machine.txt"
b="$r/archive/project/experiments"
{ sha256sum "$b"/P348*/build/batch_reduce.so "$b"/P348*/src/{build.sh,batch_reduce.c,derivatives.py,study.py} "$b"/P401*/src/{kernel.py,objective_budget_validated.py,p96_worker_audited.py} "$b"/P401*/P403*/P403_Budget_Controller.py "$b"/P407*/src/objective_budget.py "$b"/P65*/src/{p65,reference65}.py "$b"/P443*/scripts/{frozen_generation,frozen_physics}.py "$r"/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/src/slices/core.py "$r"/recovery_assets/restored/experiments/P407*/runtime/nequip/*.pth "$r"/recovery_assets/restored/experiments/P401*/raw/p403_witness/*/*/{receipt.json,trace_0.json.gz} "$x"/N14_deep_4090/confirmation/Paired_Requests.csv "$b"/P348*/P351*/P351_Paired_Effects.csv "$x"/innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip "$x"/innovation2-historical-audit-wave43/reports/W43*.md; } > "$W/config/external.sha256"
objdump -d "$b"/P348*/build/batch_reduce.so > "$W/env/installed.asm"
objdump -d "$W/env/strict/build/batch_reduce.so" > "$W/env/strict.asm"
sha256sum --quiet -c "$W/config/external.sha256"
sha256sum -c "$x"/innovation2-pretrained-edit-wave42/config/*.sha256
(cd outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS)
(cd "$x/innovation2-historical-audit-wave43" && sha256sum --quiet -c W43_SHA256SUMS)
echo "W43 and R2 OK"
git -C "$r" rev-parse HEAD
git -C "$r" status --porcelain
