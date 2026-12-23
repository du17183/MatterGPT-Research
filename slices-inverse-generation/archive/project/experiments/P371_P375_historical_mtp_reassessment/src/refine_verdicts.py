"""Separate literal mentions from resolved reasons and identify independently supported scoped STOPs."""
from collections import Counter
from pathlib import Path
import csv
import json
import re

R = Path(__file__).resolve().parents[1]
DXL = R.parents[2]
CSV = R / "P371_Historical_Stop_Classification.csv"
RULES = [
    ("F", r"未测共同|连续观测缺失|几何唯一性缺测|档案.*缺失|接口.*未就绪|条件.*缺失|依赖资产|缺.*监督|无法.*复现.*环境|分配不到|真实.*不可得|缺少.{0,20}(?:路径|文件|日志|证据|标签|状态|模型|权重|可观测)|未.{0,4}开放|前置门.*未过"),
    ("E", r"护栏.*触发|严重原生退化|精确.*不满足|正确性.*不通过|不安全|劣化|护栏.*未|合理率下降|重复.*上升|输出.*有差|端点.{0,15}下降|C2.{0,20}产出下降|多样性.{0,11}下降|破坏.*一致|太多假"),
    ("H", r"多.?倍.{0,16}(?:开销|成本)|开销大|时间过长|慢于|性能.{0,15}未达到|吞吐.{0,15}下降|本身较慢|超时|额外代价.*超过"),
    ("D", r"未超过.{0,18}(?:基线|对照|控制|标准)|强对照.{0,15}无可靠收益|对(?:同参数|等算力|同成本).{0,15}更高|相对.{0,16}(?:基线|控制|对照).{0,13}无收益|公平.*缺|严格.*对照不足"),
    ("C", r"无法.*(?:独立确认|充分辨识)|小样本|单(?:个)?.{0,8}(?:训练.?seed|种子)|未跨.{0,8}(?:seed|种子)|不同.{0,6}(?:seed|种子).*反转|置信区间.{0,12}(?:跨|过宽)|区间.{0,5}跨零|方差.{0,4}过大|统计.{0,4}不足|没有出现.*一致|(?:增量|效应|差值).{0,12}证据不足"),
    ("B", r"(?:局部|中间|机制|算子|微基准).{0,20}改善.{0,40}(?:端到端|自由生成|完整系统)|没有.{0,4}传到|无法.{0,4}传导|收益.{0,8}未.{0,3}传|已有.{0,18}诊断价值|只能.{0,8}(?:诊断|工程)|只验证.{0,12}(?:数学|接口|机制)|几何.{0,10}诊断.*未通过"),
    ("A", r"没有.{0,6}(?:机制|算法).{0,8}(?:增量|区别)|等价于既有|先前.{0,6}已经解决|已做标准边际化|与.{0,10}完全同构|简单.{0,6}复现|已有.{0,8}同一方案"),
    ("I", r"(?:贡献边界|论文贡献|原创新意|独立.*贡献).{0,15}(?:不足|不清|未闭合|不成立)|不构成.{0,6}(?:创新|论文的独立)"),
]


def read_record(row, cache):
    path = DXL / row["source"]
    if not row["line"].isdigit() or not path.is_file():
        return row["evidence"]
    keys = dict()
    if path not in cache:
        try:
            with path.open(errors="replace") as stream:
                cache[path] = stream.read(220_000).splitlines()
        except OSError:
            cache[path] = []
    lines = cache[path]
    n = int(row["line"]) - 1
    if n >= len(lines):
        return row["evidence"]
    exact = lines[n]
    if exact.lstrip().startswith("|"):
        return exact
    if re.search(r"STOP|CONDITIONAL|INCONCLUSIVE|BLOCKED|ENGINEERING_ONLY|不放行|未过|归档", exact, re.I):
        keys[exact] = None
        for line in lines[n+1:n+5]:
            if line.lstrip().startswith(("#","|")):
                break
            keys[line] = None
    return " ".join(keys) or row["evidence"]


def main():
    with CSV.open(newline="") as stream:
        records = list(csv.DictReader(stream))
    cache = {}
    for row in records:
        evidence = read_record(row, cache)
        row["normalized_reason"] = evidence[:420]
        row["independently_supported_scope"] = ""
        original = row["category"]
        if original == "G":
            scoped = ""
            stage = row["source"]
            if "P125_" in stage and re.search(r"远低于 5%|0.064%", evidence):
                scoped = "P125 I02-B，配对坐标 RMS 在本验证集的效应上限低于 5% 放行门。"
            if "P190_" in stage and re.search(r"零开销|上限", evidence):
                scoped = "P190 冻结基线、失败集合和终端覆盖修复定义下，即使零开销完全修复也不足以通过既定收益门。"
            if "P47_" in stage and re.search(r"上界低于", evidence):
                scoped = "P47 固定训练预算及 C0 的已注册门，普通 MTP 对照的区间上界低于 +3 pp。"
            if scoped and "STOP" in row["status"]:
                row["independently_supported_scope"] = scoped
                row["review"] = "已复核的限定 STOP，同方向可有重复裁决来源"
                continue
            row["category"] = "待核"
            row["review"] = "同文档还有其他结论，当前提及不转作充分 STOP"
        if row["category"] != "待核":
            continue
        if re.search(r"(?:^|[^a-z])(?:GO|STOP)\s*[/／]\s*(?:STOP|GO)", evidence) and len(evidence) < 75:
            row["review"] = "标题/比较提及，不是可单独归因的实验裁决"
            continue
        for tag, pattern in RULES:
            if re.search(pattern, evidence, re.I):
                row["category"] = tag
                row["review"] = f"同一裁决条目附近存在 {tag} 类文字证据，保留原文复核"
                break
    with CSV.open("w", newline="") as stream:
        output = csv.DictWriter(stream, records[0].keys())
        output.writeheader()
        output.writerows(records)
    status = R / "evidence/coverage.json"
    old = json.loads(status.read_text())
    old["categories"] = dict(Counter(x["category"] for x in records))
    old["scoped_G"] = sorted({r["independently_supported_scope"] for r in records if r["independently_supported_scope"]})
    status.write_text(json.dumps(old, indent=2, ensure_ascii=False))
    print(old["categories"], len(old["scoped_G"]))


if __name__ == "__main__":
    main()
