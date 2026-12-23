"""Verify immutable inputs, repairs, and delivery hashes."""
import ast
import json
from pathlib import Path
import subprocess
import re
from audit190 import ROOT,DATA,A,P184,P189,csv_rows,ARMS
from codec184 import sha,dump

REQUIRED=(
    "P190_Strong_Baseline_Audit.md",
    "P190_Failure_Registry.csv",
    "P190_Node_Coverage_Definition.md",
    "P190_Current_Coverage_Failure_Analysis.csv",
    "P190_Oracle_Repair_Upper_Bounds.csv",
    "P190_Retraining_Degradation_Analysis.md",
    "P190_GO_STOP_Decision.md",
)


def check():
    out={}
    for prior in (P184,P189):
        subprocess.run(["sha256sum","--quiet","-c","SHA256SUMS"],cwd=prior,check=True)
        out[prior.name]=len((prior/"SHA256SUMS").read_text().splitlines())
    subprocess.run(["sha256sum","--quiet","-c",str(DATA/"prereg.sha256")],cwd=ROOT,check=True)
    assert all((A/f).is_file() for f in REQUIRED)
    request=csv_rows(DATA/"P190_All_Request_Join.csv")
    assert len(request)==3072 and len({(q["baseline"],q["request"]) for q in request})==3072
    joined={(q["baseline"],q["request"]):q for q in request}
    failures=csv_rows(A/"P190_Failure_Registry.csv")
    assert len(failures)==250 and all(q["reasonable"]=="False" for q in failures)
    r=csv_rows(A/"P190_Oracle_Repair_Upper_Bounds.csv")
    assert {q["arm"]:int(q["coverage_failures"]) for q in r}=={"B3":6,"B4":15}
    assert sum(int(q["P96_attempts"]) for q in r)==61
    matched=csv_rows(A/"P190_Oracle_Selection_Per_Request.csv")
    assert len(matched)==21
    raw=json.loads((A/"oracle"/"all_reconstructed.json").read_text())
    selected={q["chosen_cif"] for q in matched if q["chosen_cif"]}
    expected={q["cif"]:q["cif_sha"] for q in raw if q["reasonable"]}
    assert selected<=expected.keys()
    for file,digest in expected.items():
        assert sha(Path(file))==digest
    for rec in raw:
        assert joined[rec["arm"],rec["request"]]["covers_failure"]=="True"
        assert 1<=rec["edits"]<=2
        assert rec["C2"] and rec["native"]
    for f in (ROOT/"src").glob("*.py"):
        ast.parse(f.read_text(),filename=str(f))
    dd=json.loads((DATA/"decision.json").read_text())
    assert dd["decision"]=="STOP" and dd["GPU_h"]==0
    assert all(dd[f].startswith("NOT_RUN") for f in ("P191","P192","P193","P194"))
    receipt=dict(status="PASS",prior_manifests=out,request_rows=len(request),failures=len(failures),oracle_requests=len(matched),
                 new_CIF_files=len(expected),oracle_p96_calls=61,stage="P190",gpu_h=0,p146_final_opened=False)
    dump(DATA/"Delivery_Verification.json",receipt)
    sheet=ROOT/"SHA256SUMS"
    with sheet.open("x") as stream:
        for f in sorted(ROOT.rglob("*")):
            if f.is_file() and f!=sheet:
                stream.write(f"{sha(f)}  {f.relative_to(ROOT)}\n")

if __name__=="__main__":
    check()
