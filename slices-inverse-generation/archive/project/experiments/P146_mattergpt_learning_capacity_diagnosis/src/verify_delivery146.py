"""Check that the requested P146 evidence exists and that decision calculations match receipts."""
from collections import Counter
from pathlib import Path
import csv
import json
import math
from p146 import *
from stats146 import ALL, CONTROLS

def main():
    pairs=list(csv_rows(SEC["F"]/"P146F_Paired_Metrics.csv"))
    q=read(MAN/"final_holdout_status.json")
    assert q["count"]==160 and q["status"]=="SEALED_NOT_EVALUATED" and not q["opened_evaluated_or_hash_read_on_sealed_roster"]
    assert len(list(csv_rows(SEC["A"]/"P146A_15_Training_Arms_Audit.csv")))==15
    assert not any("final_holdout_sealed.json" in r["path"] for r in csv_rows(MAN/"protected_dependency_receipt.csv"))
    selected=read(MAN/"selection_before_discovery.json")
    assert sha(DATA/"validation/all_arm_summary.csv")==selected["proof_source_sha"]
    assert (DATA/"discovery/all_endpoint_failure_and_identity.csv").is_file()
    ids=list(csv_rows(DATA/"discovery/all_endpoint_failure_and_identity.csv"))
    assert len(ids)==len({r["id"] for r in ids})==64*8*len(ALL)
    assert len({r["request_id"] for r in ids})==64*8
    pos={r["request_id"]:r["tape_sha"] for r in ids}
    assert all(r["tape_sha"]==pos[r["request_id"]] for r in ids)
    groups={a:len({r["model_sha"] for r in ids if r["policy"]==a+"__C2__center"}) for a in ALL}
    assert all(x==1 for x in groups.values()) and len({r["model_sha"] for r in ids})==len(ALL)
    slots=list(csv_rows(DATA/"discovery/selected_slots_with_fallback.csv"))
    assert len(slots)==2*len(ALL)*64*3
    assert sum(r["method"]=="D4" for r in slots)==len(ALL)*64*3
    log=read(SEC["H"]/"predefined_gates.json")
    assert bool(log["primary_pass"])==(float(log["primary"]["C_MLE"]["delta"])>=.03 and
                 min(float(log["primary"][r]["family_CI_low"]) for r in CONTROLS)>0)
    assert all(int(log["primary"][r]["n_paired"])==64 for r in CONTROLS)
    bags=read(HIST_MAN/"baseline_checkpoints.json")
    model=next(r["sha256"] for r in bags["current_p116"] if r["training_seed"]==9301)
    assert next(r["model_sha"] for r in ids if r["policy"].startswith("CURRENT__"))==model
    assert next(r["model_sha"] for r in ids if r["policy"].startswith("C_MLE__"))==selected["checkpoint_sha256"]
    costs=[read(p) for p in MAN.glob("*_lease_receipt.json")]
    seconds=sum(r["wall_s"] for r in costs)
    assert len(costs)==4 and seconds/3600<16 and all(not l["after"] and not l["after_error"] for l in costs)
    deliver=dict(status="PASS",history_arms=15,endpoint_rows=len(ids),paired_requests=len(pos),final_slots=len(slots)//2,
        hypotheses_per_main_family=3,training_update_seeds=1,recorded_GPU_h=seconds/3600,guard_idle_verified=4,n_final_unopened=160,
        rows_with_valid_cif=sum(r["valid"]=="True" for r in ids),stale_partial_files=len(list(DATA.rglob("*.partial"))))
    save(MAN/"final_delivery_verification.json",deliver)
    print(deliver,flush=True)

if __name__=="__main__":main()
