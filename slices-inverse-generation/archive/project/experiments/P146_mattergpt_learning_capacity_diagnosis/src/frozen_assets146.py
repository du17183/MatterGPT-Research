"""Record checked dependencies and the frozen Final status without loading its roster."""
import sys
from pathlib import Path
from p146 import *
import condition141, model141, mask30, geometry110, property111, metrics111, select111
from p141core import p116_identity, SOURCE_SPLIT

def main():
    h=read(HIST_MAN/"holdout_lock.json")
    assert h["status"]=="SEALED_NOT_EVALUATED" and h["n"]==160
    assert sha(INIT["path"])==INIT["sha256"]
    assert sha(INIT["config_path"])==INIT["config_sha256"]
    baseline=read(HIST_MAN/"baseline_checkpoints.json")
    assert sha(baseline["c2_path"])==baseline["c2_sha256"]==p116_identity()["config"]["service"]["c2_source_sha256"]
    p116=p116_identity()
    x=next(r for r in p116["models"] if r["training_seed"]==9301)
    assert sha(x["path"])==x["sha256"]
    sources=read(HIST_MAN/"holdout_lock.json")
    q=[model141.__file__,condition141.__file__,mask30.__file__,geometry110.__file__,property111.__file__,metrics111.__file__,select111.__file__,
       INIT["path"],INIT["config_path"],x["path"],SOURCE_SPLIT,HIST_MAN/"pilot_training_design.json",HIST_MAN/"holdout_lock.json",
       HIST_MAN/"validation_targets.json",HIST_DATA/"dataset_A_snapshot.jsonl.gz",HIST_DATA/"T01_queries.jsonl.gz",
       P[116]/"manifests/test_targets.json",P[116]/"manifests/experiment_lock.json", P[116]/"data/test/pools.json"]
    table(MAN/"protected_dependency_receipt.csv",[dict(path=str(p),bytes=Path(p).stat().st_size,sha256=sha(p)) for p in q])
    save(MAN/"final_holdout_status.json",dict(status=sources["status"],count=sources["n"],historical_registered_sha=sources["sha256"],
         source_lock_sha=sha(HIST_MAN/"holdout_lock.json"),opened_evaluated_or_hash_read_on_sealed_roster=False,
         proof="All inputs use known P141 validation/A, P116 archived test, and stored P76 refs"))
if __name__=="__main__":main()
