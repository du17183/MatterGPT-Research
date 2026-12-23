"""Read back immutable identities, paired sampling, endpoint records and reports."""
from collections import Counter, defaultdict
from pathlib import Path
import ast
import hashlib

import numpy as np
from request_state_manager import stream
from p141core import DATA, MAN, ROOT, SUB, V4, csv_rows, read, save, sha


def verify_source_locks():
    files=read(MAN/"gpu_input_lock.json")["inputs"]
    checked={k["path"]:k["sha256"] for k in files}
    checked.update({r["path"]:r["sha256"] for r in csv_rows(MAN/"corpus_source_sha.csv")})
    ck=read(MAN/"baseline_checkpoints.json")
    checked[str(V4/"model.py")]=read(MAN/"engineering_gate.json")["model_source_sha"]
    for item in ck["current_p116"]:
        p=Path(item.get("path",item.get("checkpoint", "")))
        if p.is_file():checked[str(p)]=item["sha256"]
    for p,d in checked.items():assert sha(p)==d,p
    return len(checked)


def stage(label,n,arms):
    p=DATA/label
    raw=read(p/"generated.json")
    ep=read(p/"evaluation/work/endpoint_records.json")
    assert len(raw)==len(ep)==n and len({r["record_id"] for r in raw})==n
    assert {r["record_id"] for r in raw}=={r["row_id"] for r in ep}
    per=defaultdict(set)
    for r in raw:
        sig=hashlib.sha256(stream(r).astype("<f8").tobytes()).hexdigest()
        assert sig==r["tape_sha256"]
        per[r["policy"]].add((r["request_id"],sig))
    assert len(per)==arms and {len(x) for x in per.values()}=={96}
    assert len({frozenset(x) for x in per.values()})==1
    phase=Counter()
    valid={}
    for r in ep:
        g=r["geometry"]
        phase[g["status"]]+=1
        if g["valid"]:
            valid[g["cif"]]=g["cif_sha256"]
    for p0,h in valid.items():assert sha(p0)==h
    for b in ("p0","alignn"):
        q=p/"evaluation/work"/b
        assert sha(q/"predictions.jsonl")==read(q/"receipt.json")["predictions_sha"]
    return dict(requests=n,arms=arms,endpoint_status=dict(phase),sha_verified_cif=len(valid))


def main():
    for p in (ROOT/"src").glob("*.py"):ast.parse(p.read_text())
    n=verify_source_locks()
    hold=read(MAN/"holdout_lock.json")
    assert hold["sha256"]==sha(SUB[145]/"final_holdout_sealed.json")
    assert read(MAN/"disjointness_proof.json")["status"]=="PASS"
    a=stage("baseline_response",576,6)
    b=stage("gpu_discovery",1632,17)
    methods=[]
    for phase in (142,143,144):
        p=SUB[phase]
        fine=read(p/"pilot_decision.json")
        for k in ("Historical_Audit.md","Literature_Review.md","Algorithm_Design.md","Experiment_Protocol.md",
                  "Data_Manifest.csv","Model_Configuration.json","Training_Configuration.json","Training_Curves.csv",
                  "Validation_Results.csv","Free_Generation_Results.csv","Paired_Metrics.csv","Ablation_Results.md",
                  "Compute_Cost.md","GO_STOP_Decision.md","SHA256SUMS"):
            assert (p/k).is_file(),(phase,k)
        methods.append(fine["status"])
    gpu=read(MAN/"gpu_lease_receipt.json")
    assert gpu["gpu_h"]<32 and gpu["status"]==0 and gpu["no_own_context"]
    save(MAN/"delivery_receipt.json",dict(status="PASS",source_identities=n,P141=a,training=b,
          gates=methods,GPU_h=gpu["gpu_h"],holdout_called=False,owned_context_released=True))
    print("verified",a,b,methods,"historical locks",n,flush=True)

if __name__=="__main__":main()
