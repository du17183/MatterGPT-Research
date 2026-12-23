"""Held composition groups and same-resource B baseline confirmation."""
from collections import defaultdict
from pathlib import Path
import os
from time import monotonic

from p400_common import OUT, EX, key, put, read, sha
from common_s01 import input_comp


def prepare():
    f=EX/"P116_independent_target_generalization/data/test/generated.json"
    lock=read(OUT/"manifests/c_source_lock.json")
    assert sha(f)==lock[f.parents[2].name][str(f)]
    exclude=read(OUT/"manifests/p397_historical64.json")+read(OUT/"manifests/p397_jobs.json")
    p395=read(EX/"P387_P395_algorithm_combination_discovery/manifests/panel.json")
    raw=[r["raw"] for r in exclude]+[q["slices"] for rr in p395.values() for q in rr if q["slices"]]
    raw += [x["slices"] for x in read(OUT/"manifests/c_inputs.json")]
    already={input_comp(r) for r in raw}
    groups={}
    tape=[r for r in read(f) if r["policy"]=="C2" and r["training_seed"]==9301 and
          r["terminal"]=="EOS_FINISHED" and r["readout_status"]=="OK" and r["slices"]]
    for r in sorted(tape,key=lambda x:key("P397/heldout/"+x["record_id"])):
        comp=input_comp(r["slices"])
        if comp in already or comp in groups:continue
        groups[comp]=r
        if len(groups)==30:break
    jobs=[dict(id=x["record_id"],raw=x["slices"],seed=x["reconstruction_seed"],target=x["target_id"],
              eligible=True,composition=c,kind="P116-heldout-for-B") for c,x in groups.items()]
    assert len(jobs)==30
    put(OUT/"manifests/b_new_holdout.json",jobs)
    print("heldout 30 non-overlapping compositions")


def run_pair():
    from run400 import base,run,cpu_map
    assert read(OUT/"P396_objective_budget_semantics/gate.json")["pass_"]
    assert (OUT/"raw/p397/batch.json").is_file()
    core=cpu_map(6)
    os.sched_setaffinity(0,{core[-1]})
    start=monotonic()
    pool=base.Pool(OUT/"runtime/b_confirm_pool",core[:-1],6)
    put(OUT/"manifests/resources_confirm.json",dict(cores=core,boot_s=monotonic()-start,gpu_h=0))
    arms=("native_serial","native_numpy","native_reverse","native_ordered","native_tiled")
    try:
        run(pool,"p397_historical64",read(OUT/"manifests/p397_historical64.json"),arms)
        run(pool,"p397_holdout",read(OUT/"manifests/b_new_holdout.json"),arms+("hard_serial","hard_ordered"))
    finally:
        pool.close()


if __name__=="__main__":
    import sys
    if sys.argv[1]=="prepare":prepare()
    else:run_pair()
