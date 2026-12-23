"""Freeze the new study after checking results, historical identities, and all deliverables."""
import ast
import csv
import json
from pathlib import Path
import re
import subprocess
from data189 import ROOT,D,OLD,sha

def rows(p):
    return list(csv.DictReader(p.open()))

def run():
    text=(ROOT/"user_protocol.md").read_text()
    required=re.findall(r"^\d+\. (\S+)$",text.split("# 十七、最终交付",1)[1].split("# 十八、",1)[0],re.M)
    assert len(required)==26
    absent=[f for f in required if f!="SHA256SUMS" and not (ROOT/f).is_file()]
    assert not absent,absent
    for code in sorted((ROOT/"src").glob("*.py")):
        ast.parse(code.read_text(),filename=str(code))
    for checksum in ("prereg.sha256","metric_and_schedule_addendum.sha256","validation_release.sha256","P186_CPU_RELEASE"):
        subprocess.run(["sha256sum","--quiet","-c",str(D/checksum)],cwd=ROOT,check=True)
    old=subprocess.run(["sha256sum","--quiet","-c","SHA256SUMS"],cwd=OLD,text=True,capture_output=True,check=True)
    if old.stdout or old.stderr:
        raise RuntimeError(old.stdout + old.stderr)
    preserved=[r for r in rows(OLD/"data/Historical_Frozen_Postcheck.csv") if r["scope"].startswith("historical") or
        "/P96_" in r["path"] or "mask30.py" in r["path"] or r["path"].endswith("constraints.py")]
    for r in preserved:
        p=Path(r["path"])
        assert not any(x.lower()=="final" for x in p.parts)
        assert sha(p)==r["sha256"],p
    sealed=len((OLD/"SHA256SUMS").read_text().splitlines())
    (ROOT/"logs/P184_after.txt").write_text(f"P184 sealed check: PASS ({sealed} files)\n")
    quality=rows(ROOT/"P189_CIF_Reconstruction_Results.csv")
    assert len(quality)==2560
    assert len({(r["arm"],r["request"]) for r in quality})==2560
    cifs={r["cif"]:r["cif_sha256"] for r in quality if r["cif"]}
    for p,v in cifs.items():
        assert sha(Path(p))==v,p
    p184={r["composition"] for r in rows(OLD/"P184_independent_generation/P184_Discovery_Targets.csv")}
    panel=rows(D/"panel_manifest.csv")
    p189={r["composition"] for r in panel if r["phase"] in ("Discovery","Confirmation")}
    assert len(p189)==128 and not(p189&p184)
    r0={r["target_id"] for r in quality}
    assert r0=={r["id"] for r in panel if r["phase"]=="Discovery"}
    results=json.loads((D/"decision.json").read_text())
    assert results["burn"]<=24
    assert all(r["status"]=="NOT_RUN" for r in rows(ROOT/"P189_Property_Conditioned_Results.csv"))
    evidence=dict(status="PASS",checked_p184_sealed_files=sealed,historical_extra_pins=len(preserved),endpoints=len(quality),
                cif_unique_files=len(cifs),required_deliverables=len(required),discovery_compositions=len(r0),prior_P146_final_accessed=False,
                gpu_hours=results["burn"])
    (D/"Delivery_Verification.json").write_text(json.dumps(evidence,indent=2)+"\n")
    target=ROOT/"SHA256SUMS"
    with target.open("x") as h:
        for f in sorted(ROOT.rglob("*")):
            if f.is_file() and f!=target:
                h.write(f"{sha(f)}  {f.relative_to(ROOT)}\n")
if __name__=="__main__":
    run()
