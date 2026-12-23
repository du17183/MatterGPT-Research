"""Produce a read-only historical evidence index with explicit gaps."""
import csv
import hashlib
import json
import os
import re
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
PROJECT = OUT.parents[1]
EX = PROJECT / "experiments"
EXTERNAL = PROJECT.parent / "experiments"
SKIP = {"logs", "runtime", "environment", "build", "checkpoints", "model_source",
        "source_snapshot", "cif", "cifs", "workers", "replays", "__pycache__", ".git",
        "P146_final", "P146F_final", "final_confirmation", "torch_cache", "evaluation", "work", "geometry", "inputs", "assets", "bundles", "raw_trace", "targets", "queues", "patches", "upstream", "generated"}
DECISION = re.compile(r"decision|all_\d+_directions_results|final_innovation_ranking|status|outcomes|registry", re.I)
RAW = re.compile(r"paired|quality|runtime|outcome|pilot|generation|gradient|failure_registry|independent|heldout|budget|seed.level|compar", re.I)
CODES = re.compile(r"(?<![\w])(?:CONDITIONAL[ _-]+GO|INCONCLUSIVE|ENGINEERING[ _-]+ONLY|DATA[ _-]+BLOCKED|HARDWARE[ _-]+BLOCKED|BUDGET[ _-]+LIMITED|BLOCKED(?:_[A-Z0-9]+)*|NOT_RUN(?:_[A-Z0-9]+)*|[A-Z][A-Z_]*_STOP|NO[ _-]+GO|STOP|GO)(?![\w])")
PHASE = re.compile(r"P(\d+)")
POS = re.compile(r"加速|降时|下降|正向|改善|提高|一致|收益|speedup", re.I)

def write(name, rows, fields=None):
    with (OUT / name).open("w", newline="", encoding="utf-8") as fp:
        if fields is None:
            fields = list(rows[0])
        writer = csv.DictWriter(fp, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()

def roots():
    for x in sorted(EX.iterdir()):
        if x.is_dir() and x != OUT and len(PHASE.findall(x.name)) and int(PHASE.search(x.name)[1]) <= 362:
            yield x
    for x in sorted(EXTERNAL.glob("20*")):
        if x.is_dir():
            yield x
    earlier = PROJECT.parent / "slices_baseline_diagnostic_20261120"
    yield earlier
    for x in sorted(PROJECT.glob("p15_*")):
        if x.is_dir():
            yield x

def collect(root):
    for base, dirs, files in os.walk(root, followlinks=False):
        base = Path(base)
        depth = len(base.relative_to(root).parts)
        dirs[:] = sorted(x for x in dirs if depth < 3 and x not in SKIP and not x.startswith(".")
                         and not (root.name.startswith("P146_") and
                                  (re.search(r"final|sealed|lockbox", x, re.I) or x in {"data", "manifests", "generated"}))
                         and not (base.name in {"data", "raw"} and not re.match(r"P\d+", x)))
        for f in sorted(files):
            path = base / f
            if path.is_symlink() or (root.name.startswith("P146_") and re.search(r"final|seal|lockbox", f, re.I)):
                continue
            if f.endswith((".md", ".py", ".c", ".cpp", ".cu", ".hpp")) or (f.endswith((".csv", ".tsv", ".jsonl")) and (RAW.search(f) or DECISION.search(f))):
                yield path

def report_codes(path, lines):
    for number, line in enumerate(lines, 1):
        if line.lstrip().startswith(("#", "-", "**", "|")) or path.suffix in {".csv", ".tsv"}:
            # Record status fields in tabular pilot/decision files and explicit verdict sentences.
            if re.search(r"allow.*STOP|GO\s*/\s*STOP|GO_STOP|GO / STOP|GO/STOP|裁决标准|\|\s*判定\s*\|", line):
                continue
            for status in sorted(set(CODES.findall(line))):
                yield number, status.replace(" ", "_").replace("-", "_"), line.strip()[:560]

def reason(line):
    if re.search(r"硬件|权重.*缺|未保存|找不到|数据.*缺|BLOCKED|依赖.*缺|未安装", line, re.I):
        return "F", "硬件或数据可用性，核对可恢复资产再决定"
    if re.search(r"护栏|非劣|非法|误剪|精度|不一致|NaN|退化|坍塌", line, re.I):
        return "E", "质量或正确性疑点，先做纠错和原语义回归"
    if re.search(r"样本|功效|单.*[Ss]eed|区间跨|独立.*未|预算|小样|CI.*0", line, re.I):
        return "C", "机制仍可检验，冻结独立设计后判断"
    if re.search(r"不公平|对照.*(缺|未)|不等.*预算|强基线|匹配.*缺", line, re.I):
        return "D", "补公平强对照，历史结果不外推"
    if re.search(r"先例|原创|成熟|工程|已有.*机制", line, re.I):
        return "B", "工程收益或任务增量需拆分"
    if POS.search(line):
        return "待核C/D/G", "行内信息不足以区分尾部效应、对照不足和充分无收益"
    return "待核A–G", "裁决行无充分因果证据，按链接人工核读"

def main():
    ledger, verdicts, inventory = [], [], []
    for root in roots():
        kind = Counter()
        root_codes = Counter()
        for path in collect(root):
            size = path.stat().st_size
            if size > 400_000:
                with path.open("rb") as f:
                    data = f.read(65536)
                mode = "schema_preview_64KiB"
            else:
                data = path.read_bytes()
                mode = "complete"
            lines = data.decode("utf-8", "replace").splitlines()
            typ = "report" if path.suffix == ".md" else ("raw_table" if path.suffix in {".csv", ".tsv", ".jsonl"} else "source")
            kind[typ] += 1
            rel = str(path.relative_to(PROJECT.parent))
            ledger.append(dict(stage=root.name, artifact=rel, artifact_type=typ, coverage=mode,
                               bytes=size, read_sha256=sha_bytes(data), lines_read=len(lines),
                               evidence_excerpt=(lines[0][:260] if lines else ""), evidence="已直接核查文件"))
            if DECISION.search(path.name) or path.name.lower().startswith("readme"):
                for number, status, excerpt in report_codes(path, lines):
                    root_codes[status] += 1
                    classification, reopen = reason(excerpt)
                    verdicts.append(dict(stage=root.name, direction=str(path.parent.relative_to(root)),
                                         original_status=status, reclassification=classification,
                                         reassessment=reopen, source=rel, line=number, excerpt=excerpt))
        print(root.name, sum(kind.values()), flush=True)
        inventory.append(dict(stage=root.name, path=str(root.relative_to(PROJECT.parent)),
                              reports=kind["report"], source=kind["source"], raw_tables=kind["raw_table"],
                              verdict_mentions=sum(root_codes.values()), codes=json.dumps(root_codes, ensure_ascii=False)))
    write("P370_Historical_Evidence_Ledger.csv", ledger)
    write("P370_Historical_Stop_Reassessment.csv", verdicts)
    write("P363_Stage_Coverage.csv", inventory)
    (OUT / "raw/history_counts.json").write_text(json.dumps(dict(roots=len(inventory),
        artifacts=len(ledger), verdict_mentions=len(verdicts), coverage=Counter(x["coverage"] for x in ledger),
        by_type=Counter(x["artifact_type"] for x in ledger), original_codes=Counter(x["original_status"] for x in verdicts)),
        ensure_ascii=False, indent=2))
if __name__ == "__main__":
    main()
