"""Publish reviewed family identities and map them to concrete archival paths."""
from collections import defaultdict
from pathlib import Path
import csv
import re

R = Path(__file__).resolve().parents[1]
EX = R.parent
DXL = R.parents[2]


def output(name, rows):
    columns = list(dict.fromkeys(x for record in rows for x in record))
    with (R / name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, columns)
        writer.writeheader()
        writer.writerows(rows)


def historical_paths():
    candidates = []
    for path in EX.iterdir():
        if not path.is_dir() or path == R:
            continue
        if re.match(r"^P\d+", path.name):
            candidates.append(path)
            candidates.extend(p for p in path.glob("P*") if p.is_dir())
        elif re.match(r"^p\d+_", path.name, re.I):
            candidates.append(path)
    p15 = EX.parent / "p15_20261122"
    if p15.exists():
        candidates.append(p15)
    out = defaultdict(list)
    for path in candidates:
        ids = re.findall(r"(?:^|_)P(\d+)[A-Z]?(?=_|$)", path.name, re.I)
        if len(ids) == 2 and int(ids[1])-int(ids[0]) <= 30:
            ids = range(int(ids[0]), int(ids[1]) + 1)
        for stage in map(int, ids):
            out[stage].append(path)
    return out


def first_evidence(paths, expected_stage):
    if expected_stage == 146:
        choices = ("P146_GO_STOP_Decision.md", "P146_README.md")
        return [p / name for p in paths for name in choices if (p / name).exists()]
    evidence = []
    for base in paths:
        local = [p for p in base.glob("*.md") if re.search(r"readme|decision|裁决", p.name, re.I)]
        local.extend(p for p in (base / "reports").glob("*.md") if re.search(r"decision|go_stop", p.name, re.I))
        evidence.extend([p for p in sorted(local) if not re.search(r"protected|holdout|Final_160", p.name, re.I)][:2])
    return evidence


def main():
    with (R / "manifests/lineage.tsv").open(newline="") as stream:
        records = list(csv.DictReader(stream, delimiter="\t"))
    tree = historical_paths()
    papers = {
        "MTP": "https://proceedings.mlr.press/v235/gloeckle24a.html | https://arxiv.org/abs/2608.00434",
        "事件Tokenizer": "https://aclanthology.org/P16-1162/ | https://proceedings.mlr.press/v80/you18a.html",
        "端点读出": "https://arxiv.org/abs/1506.03134",
    }
    for r in records:
        r["review_scope"] = "代表性谱系与摘要证据人工对齐；四个核心 MTP 阶段另有原始端点账本复算"
        r["related_sources"] = papers.get(r["family"], "见 P374_Related_Work_Comparison.csv，未逐原试验查新")
        stages = list(dict.fromkeys(map(int, re.findall(r"P(\d+)", r["origin"] + "→" + r["followup"]))))
        paths = [(stage, path) for stage in stages for path in sorted(tree.get(stage, []))[:4]]
        refs = []
        for stage, path in paths:
            refs.extend(first_evidence([path], stage)[:1])
        r["actual_dirs"] = "|".join(dict.fromkeys(str(p.relative_to(DXL)) for _, p in paths))
        r["representative_reports"] = "|".join(dict.fromkeys(str(p.relative_to(DXL)) for p in refs))
        r["first_observed_date"] = "未确认，依据原首见阶段；不以目录 mtime 代替提出日期"
        if r["id"] == "MGEN_FIXED_K2":
            r["identity_boundary"] = "外部项目背景，不计 SLICES 实验"
    targets = (
        ("P371_Algorithm_Identity_Registry.csv", records),
        ("P371_Research_Lineage.csv", records),
        ("P372_Historical_Direction_Reassessment.csv", records),
        ("P372_Positive_Evidence_Registry.csv", [r for r in records if r["strong_result"] and r["id"] != "MGEN_FIXED_K2"]),
        ("P372_Unresolved_Research_Questions.csv", [r for r in records if r["caveat"]]),
        ("P372_Reopen_Candidates.csv", [r for r in records if "REOPEN" in r["disposition"]]),
        ("P375_Historical_Reopened_Directions.csv", [r for r in records if "REOPEN" in r["disposition"]]),
    )
    for name, selected in targets:
        output(name, selected)
    print(len(records))


if __name__ == "__main__":
    main()
