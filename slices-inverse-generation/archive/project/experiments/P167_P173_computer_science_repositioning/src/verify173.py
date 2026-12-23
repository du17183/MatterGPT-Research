"""Delivery consistency assertions and immutable manifest."""
from pathlib import Path
from collections import Counter
import ast
import re
from core173 import *
from audit173 import selfcheck

def validate():
    selfcheck()
    for p in ROOT.glob("src/*.py"):
        ast.parse(p.read_text(), filename=p.name)
    for p in ROOT.rglob("*.md"):
        if p==MAN/"user_protocol.md":
            continue
        for edge in re.findall(r"\]\(([^\s()]+)\)",p.read_text()):
            if edge.startswith(("https:","http:","#")):
                continue
            assert (p.parent/edge).is_file() or edge=="SHA256SUMS",(p,edge)
    protocol=(MAN/"user_protocol.md").read_text()
    section=protocol.split("# 十四、P173 最终交付")[1].split("# 十五")[0]
    deliverables=re.findall(r"^\d+\. (\S+)$",section,re.M)
    assert len(deliverables)==19
    assert all((ROOT/p).is_file() or p=="SHA256SUMS" for p in deliverables)
    other={}
    for p in ROOT.glob("P16*/P*.md"):
        other[p.name]=p
    for p in ROOT.glob("P17*/P*.md"):
        other[p.name]=p
    for p in [q for k in ("P167","P168","P169","P170","P171") for q in next(ROOT.glob(k+"_*")).glob("P*.*")]:
        other[p.name]=p
    stage_sections=protocol.split("# 四、P167",1)[1].split("# 九、P172",1)[0]
    stage_expected=re.findall(r"^[-] (P1[67][0-9]_[\w]+\.(?:md|csv))$",stage_sections,re.M)
    assert len(stage_expected)==27,stage_expected
    assert all(p in other for p in stage_expected),[p for p in stage_expected if p not in other]
    status=csv_rows(ROOT/"P173_CPU_Prototype_Results.csv")
    values=Counter(x["result"] for x in status)
    assert values=={"STOP":9,"INCONCLUSIVE":1}
    assert all(x["P172"]=="NOT_RUN" and any(x[f"G{i}"]!="PASS" for i in range(7)) for x in status)
    receipt=csv_rows(MAN/"Frozen_Inputs_Postcheck.csv")
    assert len(receipt)==read(DATA/"history.json")["direct"]==276 and all(r["status"]=="MATCH" and r["sha256"]==r["post_sha256"] for r in receipt)
    assert sum(float(r["GPU_h"]) for r in csv_rows(ROOT/"P173_Compute_Ledger.csv"))==0.
    save(MAN/"Delivery_Verification.json",dict(status="PASS",root_deliverables=len(deliverables),
         stage_deliverables=len(stage_expected),directions=len(status),gpu_h=0,old_sha_postcheck=len(receipt)))

def seal():
    manifest=ROOT/"SHA256SUMS"
    with manifest.open("x") as out:
        for p in sorted(ROOT.rglob("*")):
            if p==manifest or not p.is_file():
                continue
            if "cache" in p.relative_to(ROOT).parts:
                continue
            out.write(f"{sha(p)}  {p.relative_to(ROOT)}\n")

if __name__=="__main__":
    assert_cpu()
    validate()
    seal()
