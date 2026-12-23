#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
sha256sum -c --quiet SHA256SUMS
python3 - <<'PY'
import csv
from pathlib import Path
def table(path):
    with open(path) as f:
        return list(csv.DictReader(f))
summary=table("G01_G10_Research_Total_Table.csv")
assert [r["id"] for r in summary]==[f"G{i:02d}" for i in range(1,11)]
assert all(Path(r["report"]).is_file() for r in summary)
results=table("Real_End_to_End_Throughput.csv")
baseline=[r for r in results if r["arm"]=="g01-staged"][0]
assert baseline["requested"]=="105"
assert baseline["reasonable"]=="91"
assert baseline["unique"]=="85"
assert [(r["requested"],r["reasonable"],r["unique"]) for r in results if r["arm"]!="g01-staged"]==[("48","44","44")]*4
budget=table("Fixed_Time_Budget_Comparison.csv")
assert len(budget)==12 and {r["budget_s"] for r in budget}=={"60","120","300"}
assert all(int(r["terminal_by_cut"])+int(r["unresolved_by_cut"])==int(r["requested"]) for r in budget)
formal=table("Independent_Confirmation_Results.csv")
assert formal[0]["status"]=="NOT_RUN"
print("Decision tables and budget denominators verified.")
PY
