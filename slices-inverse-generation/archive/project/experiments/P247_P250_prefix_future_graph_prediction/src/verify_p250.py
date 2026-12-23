"""Verify staged artifacts and the non-execution boundary without a model import."""
from collections import Counter
from pathlib import Path
import ast
import csv
import json
import numpy as np

from deliver_p250 import A,B,C,E,F,H,ROOT,sha

def load(p):
    return json.loads(p.read_text())

def read_csv(p):
    with p.open() as f:
        return list(csv.DictReader(f))

def validate():
    manifest=read_csv(F/"P250_Prefix_Data_Manifest.csv")
    assert len(manifest)==4608
    assert sha(F/"P250_Prefix_Data_Manifest.csv")==sha(A/"P247_Prefix_Dataset_Manifest.csv")
    assert sha(ROOT/"prereg.md")== (ROOT/"prereg.sha256").read_text().split()[0]
    assert len({q["structure_id"] for q in manifest if q["split"]=="Train"})==768
    assert len({q["structure_id"] for q in manifest if q["split"]=="Validation"})==384
    assert not {q["composition"] for q in manifest if q["split"]=="Train"}&{q["composition"] for q in manifest if q["split"]=="Validation"}
    assert all(Counter(r["semantic_phase"] for r in manifest if r["split"]==s)==
        dict.fromkeys(("node","edge","endpoint","closure"),n) for s,n in (("Train",768),("Validation",384)))
    assert all(load(A/"i16_replay_receipt.json")["files"][k]["exact_files"] for k in
           ("I16.pt","I16_aux.pt","I16_learning.csv","I16_null.pt","I16_null_aux.pt","I16_null_learning.csv"))
    for p,digest in load(A/"i16_replay_receipt.json")["historical_inputs"].items():
        assert sha(H/p)==digest
    for name in ("input_locks.json","frozen_eval_lock.json"):
        for p,digest in load(H/"P225_shared_audit"/name).items():
            assert sha(Path(p))==digest
    checks=read_csv(A/"P247_Separate_Invariance_Transforms.csv")
    assert len(checks)==480 and all(r["pass_invariants"]=="True" for r in checks)
    cfg=load(F/"P250_Training_Configuration.json")
    assert cfg["status"]=="NOT_RUN" and cfg["actual_pfgp_requests"]==cfg["actual_updates"]==0
    for area,pattern in ((B,"*.csv"),(C,"*.csv")):
        assert all(r["status"]=="NOT_RUN" for p in area.glob(pattern) for r in read_csv(p))
    for p in (ROOT/"src").glob("*.py"):
        ast.parse(p.read_text())
    # No target-leak conversion. Known partial count subtraction has equal absolute error by identity.
    possible={}
    for split in ("Train","Validation"):
        for phase in ("node","edge","endpoint","closure"):
            subset=[r for r in manifest if r["split"]==split and r["semantic_phase"]==phase]
            y=np.array([json.loads(r["complete_labels"])[:3] for r in subset])
            b=np.array([json.loads(r["partial_labels"])[:3] for r in subset])
            assert (y-b>=0).all()
            possible[f"{split}/{phase}"]=dict(remaining_medians=np.median(y-b,axis=0).tolist(),
                   all_three_counts_already_complete=int(((y-b)==0).all(-1).sum()),n=len(y))
    with (A/"P247_Residual_Label_Support.json").open("x") as f:
        json.dump(possible,f,indent=2)
        f.write("\n")
    print("Verified 4,608 prefixes, 480 named transformations, 6 replay files and all frozen input locks.")
if __name__=="__main__":
    validate()
