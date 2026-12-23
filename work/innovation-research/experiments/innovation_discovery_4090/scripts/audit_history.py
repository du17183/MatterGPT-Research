"""Index recognized experiment IDs and keep source digests for decisions we extract."""
import csv
import hashlib
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

base, out = map(Path, sys.argv[1:])
tracked = subprocess.check_output(["git", "-C", str(base), "ls-files", "-z", "archive", "docs", "manifests"]).decode().split("\0")
by_phase = defaultdict(list)
for name in filter(None, tracked):
    for part in Path(name).parts[1:-1]:
        if re.match(r"^P\d+(?:_P\d+|[A-Z])?_", part):
            by_phase[part].append(name)
def csv_rows(name):
    with (base / "manifests" / name).open() as handle:
        return list(csv.DictReader(handle))

index = csv_rows("EXPERIMENT_INDEX.csv")
decisions = csv_rows("DECISION_INDEX.csv")
for row in index:
    by_phase.setdefault(row["phase_directory"], [])
indexed = defaultdict(list)
for row in decisions:
    indexed[row["phase_directory"]].append(row)
covered = defaultdict(list)
for phase, paths in by_phase.items():
    ids = list(map(int, re.findall(r"(?:^|_)P(\d+)", phase)[:2]))
    if ids:
        for number in range(ids[0], ids[-1]+1):
            if number <= 445:
                covered[number].append((len(ids) > 1, phase, paths))

fields = "historical_id method_name actual_algorithm source_path report_path data_split baseline training_budget evaluation_metric result confidence_interval failure_reason decision evidence_hash".split()
def first_field(lines, pattern):
    return next((m.group(1).strip()[:430] for line in lines if (m := re.search(pattern, line, re.I))), "")

def evidenced_sentence(lines, pattern):
    return next((" ".join(line.split())[:430] for line in lines
                 if not line.lstrip().startswith(("#","[","|---")) and re.search(pattern,line,re.I)), "")

selected = {
  116: dict(actual_algorithm="C2 动态周期拓扑状态约束解码及 D4 候选选择", data_split="128 个外部组成目标，三份冻结 MLE 权重",baseline="同模型无 C2 配对生成；D2 与 D4 共享候选池",training_budget="冻结权重推理",evaluation_metric="合理 CIF 率及 D4 指纹、多样性与代理护栏",
            result="C2 提升 +20.67 pp（69.34%→90.01%）",confidence_interval="总体 [16.93,24.61] pp",decision="GO"),
  406: dict(actual_algorithm="有序 FP64 批有限差分及物理评价预算控制", data_split="58 个独立持出组成，51 对成功端点",baseline="同机器串行 L-BFGS-B，Native 与 Hard 两个预算合同",training_budget="无训练",evaluation_metric="完整 P96 降时、求解轨迹及 CIF 一致性",
            result="Native +7.05%，Hard +5.14%；两合同轨迹/CIF 51/51 一致",confidence_interval="Native [3.30%,10.33%]，Hard [0.58%,9.67%]",decision="GO B3"),
  410: dict(actual_algorithm="冻结 MatterGPT+C2、P96+B3、性质评价及 D4 的同资源重放",data_split="32 个 P116 外部目标中的固定重放包",baseline="同锁定资源系统对照",training_budget="冻结模型推理证据回放",evaluation_metric="固定资源合理唯一 CIF/min",
            result="70.50 与 52.92 个合理唯一 CIF/min 的独立列；冻结论文保留 C2+B3",decision="CONDITIONAL_GO"),
}


with (out / "Historical_Innovation_Inventory.csv").open("w") as handle:
    writer = csv.DictWriter(handle, fields)
    writer.writeheader()
    for number in range(446):
        choices = sorted(covered[number], key=lambda x: (x[0], x[1]))
        if number == 146:
            writer.writerow({"historical_id": "P146", "method_name": "; ".join(sorted({i[1] for i in choices})), "decision": "SEALED_FINAL_CONTENT_UNREAD"})
            continue
        if not choices:
            writer.writerow({"historical_id": f"P{number}", "decision": "EVIDENCE_MISSING_IN_FROZEN_INDEX"})
            continue
        phase = choices[0][1]
        matching = [p for _, _, paths in choices for p in paths if "P146" not in p]
        reports = [p for p in matching if re.search(r"(?i)(decision|go_stop|research_summary).*\.(md|json)$", Path(p).name)]
        reports.sort(key=lambda p: (not re.search(rf"\bP{number}(?:_|\b)", Path(p).name), len(p), p))
        declared = indexed[phase]
        report = next((r["source"] for r in declared if (base/r["source"]).is_file()), None)
        if not report:
            report = next((r for r in reports if (base/r).is_file()), "")
        reading = (base/report).read_bytes() if report else b""
        lines = reading.decode("utf-8", "replace").splitlines()
        source = next((p for p in matching if "/src/" in p and p.endswith(".py")), "")
        statuses = sorted({r["explicit_status"] for r in declared if r["explicit_status"] != "See source"})
        head = next((s.lstrip("# ") for s in lines if s.startswith("# ")), "")
        markers = first_field(lines, r"^\s*(?:[-*]\s*)?\*{0,2}(?:decision|结论|裁决)\*{0,2}\s*[:：]\s*(.+)")
        bold = first_field(lines, r"^\s*\*\*((?:[A-Z][A-Z0-9_ /-]+)[^*]*)\*\*")
        record=dict(
            historical_id=f"P{number}", method_name="; ".join(sorted({i[1] for i in choices})),
            actual_algorithm=head or (phase.replace("_"," ") if phase else ""), source_path=source, report_path=report,
            data_split=first_field(lines,r"(?:data split|划分)\s*[:：]\s*(.+)"),
            baseline=first_field(lines,r"(?:baseline|基线)\s*[:：]\s*(.+)"),
            training_budget=first_field(lines,r"(?:training budget|训练预算)\s*[:：]\s*(.+)"),
            evaluation_metric=first_field(lines,r"(?:primary endpoint|主要指标|主要终点)\s*[:：]\s*(.+)"),
            result=first_field(lines,r"(?:result|结果)\s*[:：]\s*(.+)"),
            confidence_interval=first_field(lines,r"(?:95%\s*(?:CI|置信区间))\s*[:：]?\s*(\[[^\]]+\])"),
            failure_reason=first_field(lines,r"(?:failure reason|失败原因|停止原因)\s*[:：]\s*(.+)"),
            decision="; ".join(statuses) or markers or bold or ("SEE_ATTESTED_SOURCE" if report else "EVIDENCE_MISSING_FOR_DECISION"),
            evidence_hash=hashlib.sha256(reading).hexdigest() if reading else "",
        )
        fallback_patterns={
          "data_split":r"(?:held.out|train/dev|dev(?:elopment)? split|train/test|validation set)|(?:独立持出|开发集|校准集|训练集|验证集)",
          "baseline":r"基线|baseline|对照组|对照臂",
          "training_budget":r"训练.{0,12}(?:种子|步|GPU.小时)|(?:steps|seeds|training budget).{0,16}[0-9]",
          "evaluation_metric":r"评价指标|主要终点|报告指标|primary endpoint",
          "result":r"\d\s*(?:%|pp|秒|/\d)|95%\s*CI",
          "failure_reason":r"未通过|停止原因|失败归因|failed|未达到|超时"
        }
        for field, pattern in fallback_patterns.items():
            if not record[field]:
                record[field]=evidenced_sentence(lines,pattern)
        record.update(selected.get(number,{}))
        writer.writerow(record)
print(f"Inventory 446 IDs, indexed phases {len(by_phase)}, named IDs {len(covered)}")
