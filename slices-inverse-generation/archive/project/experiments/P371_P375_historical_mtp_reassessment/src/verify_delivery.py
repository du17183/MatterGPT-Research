"""Check archive counts, hashes and required independent evidence."""
import ast
import csv
import hashlib
import json
from pathlib import Path
import re

R = Path(__file__).resolve().parents[1]


def table(relative):
    with (R / relative).open(newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    protocol = (R / "manifests/user_protocol.md").read_text()
    paths = set(re.findall(r"(P37[1-5]_[A-Za-z0-9_]+\.(?:md|csv))", protocol))
    absent = [p for p in sorted(paths) if not (R / p).is_file()]
    assert not absent, absent
    scope = json.loads((R / "evidence/final_inventory.json").read_text())
    assert scope["roots"] == len(scope["full_scope_shard_index"])
    assert len({s["root"] for s in scope["full_scope_shard_index"]}) == scope["roots"]
    assert "pending" not in scope["scan_mode"]
    rows = table("evidence/core_sha_verification.csv")
    assert len(rows) == 696 and all(r["status"] == "MATCH" for r in rows)
    assert len(table("evidence/selected_weight_hashes.csv")) == 12
    assert sum(int(x["raw_n"]) for x in table("evidence/p86_all_budget_recompute.csv") if x["budget"] == "selected") == 4800
    assert len(table("evidence/p89_full2000_recompute.csv")) == 15
    ids = [r["id"] for r in table("P374_Feasibility_Ranking.csv")]
    assert len(ids) == len(set(ids)) == 20
    top = table("P375_Top5_Feasibility.csv")
    assert [x["id"] for x in top] == ids[:5]
    assert all(float(r["gpu_used_h"]) == 0 for r in top)
    assert len(list((R / "evidence/top5_numeric_probe.csv").open())) > 300
    assert len(table("evidence/top5_singleton_codec.csv")) == 64
    assert len(table("evidence/top5_repair_bounds.csv")) == 21
    assert len(table("evidence/top5_dispatch.csv")) == 4
    for path in (R / "src").glob("*.py"):
        ast.parse(path.read_text(), filename=str(path))
    for manifest in (R / "manifests").glob("*.sha256"):
        for row in manifest.read_text().splitlines():
            sha, name = row.split(maxsplit=1)
            assert hashlib.sha256((R / name).read_bytes()).hexdigest() == sha, name
    print(f"PASS: {len(paths)} required docs/tables, {scope['roots']} scopes, 696 historical checksums, 20 ideas, 5 measured CPU probes")


if __name__ == "__main__":
    main()
