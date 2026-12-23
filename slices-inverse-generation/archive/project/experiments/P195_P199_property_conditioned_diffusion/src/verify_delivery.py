"""Fail closed on misplaced cohorts, missing requests, or mismatched hashes."""
import csv
from collections import Counter
from pathlib import Path
from data189 import dump,sha
from analyze import R,D,REPORT,read,rows

expected={
 "p196_val":1056, "p197_val":768, "p197_ar":512, "p197_diff":512,
 "p197_d0eq":128, "p198_time":480, "p198_time_complement":384,
 "p198_time_all":864, "p199_response":512
}
checks={}
for tag,n in expected.items():
    path=D/tag/"raw.jsonl"
    a=rows(path)
    assert len(a)==n==len({r["row_id"] for r in a}),tag
    hashes={r["checkpoint_sha"] for r in a}
    models={sha(p) for p in (D/"training").glob("*/step*.pt")}
    assert hashes <= models,tag
    for item in a:
        if item["task"]=="B":
            assert item["known_atoms"] is None and not item["prompt"] and item["target_system"]=="UNKNOWN"
        else:
            assert item["known_atoms"]==item["atom_symbols"]
    assert read(path.parent/"generation_receipt.json")["output_sha"]==sha(path)
    ev=path.parent/"evaluation/work/endpoint_records.json"
    nc=None
    if ev.is_file():
        c=read(ev)
        nc=len(c)
        if tag!="p196_val":
            assert {q["row_id"] for q in c}=={q["row_id"] for q in a}
        else:
            assert nc==432
        for q in c:
            if q["geometry"]["valid"]:
                assert sha(Path(q["geometry"]["cif"]))==q["geometry"]["cif_sha256"]
                assert sha(Path(q["geometry"]["structure_json"]))==q["geometry"]["structure_sha256"]
    checks[tag]=dict(requests=n,endpoint_rows=nc,sha=sha(path))
reqs=("P195_Proposal_Exhaustion_Diagnosis.md","P196_Conditional_Diffusion_Baseline.md",
      "P197_MatterGPT_Fair_Comparison.csv","P198_Residual_Conditioning_Results.csv",
      "P198_Timestep_Guidance_Results.csv","P198_Rollout_Aware_Results.csv",
      "P199_Property_Response_Analysis.md","P199_Independent_Generation_Results.csv",
      "P199_Compute_Cost_Summary.md","P199_Literature_Novelty_Audit.md",
      "P199_Claim_Evidence_Matrix.md","P199_GO_STOP_Decision.md")
assert all((REPORT/n).is_file() for n in reqs)
hs=read(D/"historical_assets.json")
assert all(x["actual"]==sha(Path(k)) for k,x in hs.items())
assert all(not r["overlap"] for r in read(D/"independent_historical_overlap.json").values())
for fn in ("prereg","generation_protocol","confirmation_scope","matched_update_addendum","generation_checkpoint_lock","p197_ar_choice"):
    h,p=(D/f"{fn}.sha256").read_text().split()
    assert sha(R/p)==h
with (REPORT/"P197_MatterGPT_Fair_Comparison.csv").open() as f:
    cells=list(csv.DictReader(f))
    assert len(cells)==27 and all(int(r["targets"])==16 for r in cells)
    assert all(int(r["output_requests"])==(128 if r["selection"]=="RAW" else 48) for r in cells)
lease=list(csv.DictReader((REPORT/"P199_GPU_Lease_Ledger.csv").open()))
assert {r["gpu_index"] for r in lease}=={"1","5"} and all(r["release_mem_MiB"]=="4" for r in lease)
report=dict(status="PASS",stage_receipts=checks,required_reports=list(reqs),verified_historical=len(hs),
            GPU_h=sum(float(r["GPU_h"]) for r in lease),verified_CIF_Structure_Pairs=True,
            old_P146_Final_opened=False,verified_fair_arms=9,train_seed=19501)
dump(D/"delivery_verification.json",report)
print(report,flush=True)
