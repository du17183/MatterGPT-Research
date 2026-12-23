"""Merge one checked shard pair per scoped root and publish explicit coverage counts."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import json
import re

from scan_assets import COLS, D_COLS, R, local, root_specs, rows


def choices():
    full = R / "evidence/inventory"
    bounded = R / "evidence/inventory_bounded"
    for path, scope in root_specs():
        key = local(path).replace("/", "__") if path.name == "logs" else path.name
        key = re.sub(r"[^A-Za-z0-9_.-]+", "_", key)
        for base in (full, bounded):
            dir_list = base / (key + ".dirs.csv")
            file_list = base / (key + ".csv")
            if not dir_list.is_file() or not file_list.is_file():
                continue
            with dir_list.open(newline="") as stream:
                primary = next(csv.DictReader(stream), None)
            if primary is None or primary["path"] != local(path):
                continue
            yield dict(root=local(path), scope=scope, mode="regular" if base == full else "bounded",
                       files=str(file_list.relative_to(R)), directories=str(dir_list.relative_to(R)))
            break
        else:
            yield dict(root=local(path), scope=scope, mode="pending", files="", directories="")


def main():
    shards = list(choices())
    missing = [s["root"] for s in shards if s["mode"] == "pending"]
    if missing:
        raise SystemExit(f"No final archive until all root shards exist: {missing}")
    mode = Counter(s["mode"] for s in shards)
    categories = Counter()
    kinds = Counter()
    text_categories = Counter()
    stage_paths = defaultdict(set)
    problem_samples = []
    size_read = 0
    root_dirs = set()
    with (R / "P371_File_Audit_Manifest.csv").open("w", newline="") as fstream, (R / "evidence/all_directories.csv").open("w", newline="") as dstream:
        fw = csv.DictWriter(fstream, COLS)
        dw = csv.DictWriter(dstream, D_COLS)
        fw.writeheader()
        dw.writeheader()
        for shard in shards:
            with (R / shard["files"]).open(newline="") as stream:
                stats = Counter()
                for row in csv.DictReader(stream):
                    assert row["path"] == shard["root"] or row["path"].startswith(shard["root"] + "/"), (shard, row["path"])
                    fw.writerow(row)
                    stats[row["coverage"]] += 1
                    categories[row["coverage"]] += 1
                    kinds[row["kind"]] += 1
                    size_read += int(row["read_bytes"] or 0)
                    if row["kind"] in {"text", "structured_text", "source"}:
                        text_categories[row["coverage"]] += 1
                    if row["coverage"] in {"unreadable", "sealed", "opaque_dependency_or_link"} and len(problem_samples) < 50:
                        problem_samples.append((row["coverage"], row["path"], row["note"]))
                shard["file_classes"] = dict(stats)
            with (R / shard["directories"]).open(newline="") as stream:
                n = 0
                for row in csv.DictReader(stream):
                    dw.writerow(row)
                    root_dirs.add(row["path"])
                    n += 1
                    name = Path(row["path"]).name
                    for stage in re.findall(r"(?:^|[_-])P(\d+)[A-Z]?(?=[_-]|$)", name, re.I):
                        stage_paths[int(stage)].add(row["path"])
                shard["directories_visited"] = n
    phases = []
    for stage in range(371):
        records = stage_paths[stage]
        phases.append(dict(stage=f"P{stage}", literal_dirs=len(records), path="|".join(sorted(records)),
                           note="文字相符，跨阶段聚合条目可只含两端编号" if records else "未按目录名定位，可能被聚合或无编号"))
    rows(R / "P371_Phase_Name_Coverage.csv", tuple(phases[0]), phases)
    coverage = dict(roots=len(shards), roots_by_scope=Counter(s["scope"] for s in shards), scan_mode=mode,
                    directories_visited=len(root_dirs), directory_controls=problem_samples, file_classes=categories,
                    file_kinds=kinds, text_file_classes=text_categories, content_bytes_read=size_read,
                    stage_labels_observed=sum(stage in stage_paths and bool(stage_paths[stage]) for stage in range(371)),
                    full_scope_shard_index=shards)
    (R / "evidence/final_inventory.json").write_text(json.dumps(coverage, indent=2, ensure_ascii=False))
    print(f"{len(shards)} roots, {len(root_dirs)} directories, {sum(categories.values())} records, {mode}")
    print(dict(categories), flush=True)


if __name__ == "__main__":
    main()
