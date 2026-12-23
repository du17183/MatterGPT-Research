from time import monotonic
import os
from p400_common import OUT, read, put
from run400 import base, cpu_map, run

assert (OUT/"raw/p397_holdout/batch.json").is_file()
assert read(OUT/"P396_objective_budget_semantics/gate.json")["pass_"]
base.STAGED=OUT/"src/staged400_lean.py"
cores=cpu_map(6)
os.sched_setaffinity(0,{cores[-1]})
now=monotonic()
pool=base.Pool(OUT/"runtime/lean_p397",cores[:-1],6)
try:
    put(OUT/"manifests/lean_resources.json",dict(cores=cores,boot_s=monotonic()-now,gpu_h=0))
    run(pool,"p397_lean",read(OUT/"manifests/b_new_holdout.json"),("legacy_native","native_ordered","native_reverse"))
finally:
    pool.close()
