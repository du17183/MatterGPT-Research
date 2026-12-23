"""Check deliverable structure, numeric anchors, and local source links."""
import ast
import csv
import hashlib
import json
import re
from pathlib import Path

R=Path(__file__).resolve().parent
names="""P224_README.md
P220_AR_Fixed_K2_Closure.md
P220_All_Algorithms_Evidence_Audit.csv
P221_Thesis_Route_Comparison.csv
P221_Computer_Science_Contribution_Audit.md
P222_Fixed_K2_Novelty_Audit.md
P222_RC_NFGD_Novelty_Audit.md
P222_C2_Novelty_Audit.md
P222_Prior_Work_Comparison.csv
P223_Final_Thesis_Title.md
P223_Research_Framework.md
P223_Contribution_Statements.md
P223_Thesis_Outline.md
P223_Abstract_CN.md
P223_Abstract_EN.md
P223_Defense_QA.md
P224_Required_Experiments.csv
P224_Experiment_Gap_Analysis.md
P224_Final_Route_Decision.md
P224_Claim_Evidence_Matrix.md""".split()
assert all((R/name).is_file() and (R/name).stat().st_size for name in names)
for file in R.glob("*.py"):
    ast.parse(file.read_text(),filename=str(file))
for file in R.glob("*.csv"):
    with file.open(newline="") as f:
        records=list(csv.reader(f))
        for i, row in enumerate(records,1):
            assert len(row)==len(records[0]),(file.name,i,len(row),len(records[0]))
link_count=0
for file in R.glob("*.md"):
    if file.name=="P220_P224_User_Protocol.md":
        continue
    for link in re.findall(r"\]\(([^)]+)\)",file.read_text()):
        if link.startswith(("http://","https://")):
            continue
        link=link.split("#",1)[0]
        if link=="SHA256SUMS":
            continue
        path=re.sub(r":\d+$","",link)
        assert (file.parent/path).exists(),(file.name,path)
        link_count+=1
with (R/"P221_Thesis_Route_Comparison.csv").open() as f:
    rr=list(csv.reader(f))[1:4]
    assert all(sum(map(int, r[1:8]))==int(r[8]) for r in rr)
nums=json.loads((R/"P220_Recomputed_Evidence.json").read_text())
assert nums["fixed_k2"]["n"]==128 and nums["rc_nfgd"]["MaxF"]["n"]==256
assert nums["mattergpt"]["116"]["C0"]=={"valid":2130,"n":3072}
assert nums["mattergpt"]["116"]["C2"]=={"valid":2765,"n":3072}
assert nums["p218"]["M5"]["qualified"]==16 and nums["p218"]["M2"]["qualified"]==23
sources={}
for f in ("P220_Numeric_Source_SHA256.json","P220_Claim_Source_SHA256.json"):
    for p,h in json.loads((R/f).read_text()).items():
        if p in sources:
            assert h==sources[p]
        sources[p]=h
sources.pop(str(R/"P220_Recomputed_Evidence.json"),None)
for path,h in sources.items():
    check=hashlib.sha256()
    with Path(path).open("rb") as data:
        for chunk in iter(lambda:data.read(2**20),b""):
            check.update(chunk)
    assert check.hexdigest()==h,path
print(len(names),"required documents plus SHA manifest; local links:",link_count,"; source hashes:",len(sources))
