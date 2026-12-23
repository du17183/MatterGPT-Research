#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
r=../../../../slices-inverse-generation
source "$r/.rebuild_local/activate-cpu.sh"
python -B src/independence.py
python -B src/lock.py
(cd "$r"/local_runs/run-fetch-resumed/assets/weights && sha256sum -c SHA256SUMS)
sha256sum src/*py src/*sh src/*.md config/*json raw/independence.json ../innovation2-wave48/{SHA256SUMS,config/policy.json,raw/paths.csv,raw/timing.csv} ../innovation2-i11-rescue/src/plan.py ../GPU_RECON_4090/source/pipeline.py ../innovation2-cross-wave{1/src/audit,7/src/audit,37/src/audit_live}.py "$r"/local_runs/run-fetch-resumed/assets/weights/{SHA256SUMS,*.pt} ../innovation2-batch01/raw/timing{.csv,_summary.json} ../innovation2-batch02/config/import-costs.json ../innovation2-wave8/config/c2-snapshot.json \
 ../innovation2-{wave8/src/split_device,routing-ablation/src/pool_selection,routing-ablation/src/pool_decode,wave7/src/shared_geometry,wave7/src/staged_bootstrap,wave2/src/resident_worker,wave2/src/resident_proxy,batch02/I11/algorithm,batch03/I11/energy,batch04/I11/algorithm}.py \
 ../GPU_RECON_4090/source/{p96_worker,select_d4}.py ../../archive/project/experiments/{P314*/build/ordered_stage2.so,P348*/build/batch_reduce.so,P401*/src/objective_budget_validated.py} \
 ../../archive/project/scripts/evaluate.py "$r"/.venv-rebuild/lib/python3.10/site-packages/ase/neighborlist.py \
 "$r"/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/src/slices/core.py >config/pre.sha256
(cd ../../../../outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS) >logs/R2.pre
git add src config .gitignore
git -c user.name='I11 Research' -c user.email='local@localhost' commit -qm 'Preregister W49-A matched factorial attribution with 12 disjoint panels and mirrored order'
git rev-parse HEAD
