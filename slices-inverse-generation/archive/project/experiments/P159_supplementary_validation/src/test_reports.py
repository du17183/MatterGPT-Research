"""Generate a blocked-case preview that exercises output formats without new results."""
from pathlib import Path
from shutil import copyfile,copytree
import json
import reports

source=reports.ROOT
root=source/"logs"/"report_preflight_fixed"
root.mkdir(exist_ok=False)
for d in ("manifests","data",*(x.name for x in reports.DIRECTORIES)):
    (root/d).mkdir()
for file in ("compression.json","power.json"):
    copyfile(source/"manifests"/file,root/"manifests"/file)
for scope, files in ((2,["P159S2_Compression_Matching.csv"]),(6,["Sample_Size_By_Metric.csv"])):
    orig=reports.DIRECTORIES[scope]
    for name in files:
        copyfile(orig/name,root/orig.name/name)
dst=root/reports.ANALYSIS.name
for p in (source/"logs/analysis_preflight").glob("*.csv"):
    copyfile(p,dst/p.name)
for p in (source/"manifests").glob("*receipt_gpu.json"):
    copyfile(p,root/"manifests"/p.name)
reports.ROOT=root
reports.DATA=root/"data"
reports.MAN=root/"manifests"
reports.ANALYSIS=dst
reports.DIRECTORIES=[root/x.name for x in reports.DIRECTORIES]
assert reports.describe()=="INCONCLUSIVE"
assert not json.loads((reports.MAN/"final_status.json").read_text())["p160_allowed"]
assert len(list(root.glob("P159S_*.md")))==9
print("PASS: preview blocked-case rendering and no false P160 admission")
