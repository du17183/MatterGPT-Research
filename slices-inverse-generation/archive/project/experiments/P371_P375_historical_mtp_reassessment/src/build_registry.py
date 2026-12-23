"""Build phase, asset and status registers from scanned evidence and curated lineage."""
import csv
import re
import json
from collections import Counter, defaultdict
from pathlib import Path

R=Path(__file__).resolve().parents[1]
DXL=R.parents[2]
EX=R.parent
OLD=EX/"P363_P370_historical_reassessment"
UNKNOWN="未核查"
CODE=re.compile(r"CONDITIONAL[_ -]+GO|INCONCLUSIVE|ENGINEERING[_ -]+ONLY|HARDWARE[_ -]+BLOCKED|BUDGET[_ -]+LIMITED|DATA[_ -]+BLOCKED|(?:NO[_ -]+)?GO|NOT[_ -]+RUN|STOP")
FIELDS={
 "research_question":r"目标|研究问题|假设|objective",
 "mechanism":r"机制|算法|结构化|mechanism",
 "training":r"优化器|学习率|训练配置|训练方式|训练预算|adamw|optimizer",
 "architecture":r"Transformer|MatterGPT|C2|GNN|D3PM|backbone",
 "data":r"数据集|数据来源|dataset|split|Alexandria|MP20",
 "checkpoint":r"checkpoint|权重",
 "seed":r"seed|种子",
 "compute":r"GPU·h|CPU·h|GPU.*小时|资源",
 "baseline":r"基线|baseline|对照组|matched",
 "metric":r"主指标|主终点|MAE|CIF|原型指标",
 "result":r"95%|收益|加速|单点|通过|量化",
 "decision":r"CONDITIONAL GO|INCONCLUSIVE|ENGINEERING_ONLY|BLOCKED|STOP|\bGO\b",
 "failure":r"失败|未通过|阻塞|归档|不足|资料缺失|未确认",
 "not_done":r"NOT_RUN|未运行|未执行|未启动|待验证",
 "dependency":r"前置|依赖|只有|准入",
}
def rd(p,delimiter=","):
    with p.open(newline="",encoding="utf8") as f:return list(csv.DictReader(f,delimiter=delimiter))
def wr(p,rows):
    cols=list(dict.fromkeys(k for r in rows for k in r))
    with p.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,cols);w.writeheader();w.writerows(rows)
def classification(x):
    line=x.lower()
    if any(k in line for k in ("零开销","零成本上界","实用带内","upper bound below","上界低于","远低于 5%")):
        return "G", "限定该合同；人工确认后才关闭"
    tests=[
        ("F",r"hardwar|data_blocked|memory|cuda.*阻塞|缺权重|缺数据|接口.*未|缺.*日志|显存.*不足|未安装|依赖冲突"),
        ("E",r"护栏|非劣|错误剪枝|非法|不等价|误差超|输出差|几何退化|显著劣|退化|坍塌"),
        ("H",r"过慢|效率不足|实测慢于|开销过|延迟.*增加|慢于|高昂|耗时.*增加"),
        ("D",r"强基线|等预算|不公平|对照.*未|对照缺失|对照不"),
        ("C",r"单.*seed|功效|样本量|区间跨零|未复现|budget_limited|independent.*未"),
        ("B",r"局部.*收益|热路径|算子|端到端.*未|未.*完整系统"),
        ("I",r"贡献.*不清|原创|论文.*边界|独立贡献.*缺|原创性"),
        ("A",r"完全等同|机制重复|相同目标.*已有|已有.*解决"),
    ]
    for k,p in tests:
        if re.search(p,line,re.I):return k,"机器初分，核对相邻证据"
    return "待核","退出标签或证据不足"

def excerpt(paths, regex):
    for p,lines in paths:
        for i, s in enumerate(lines,1):
            if len(s.strip())<8 or s.startswith("|---") or not re.search(regex,s,re.I):continue
            return s.strip()[:260],f"{p}:{i}"
    return UNKNOWN,""
def dir_join(inv):
    path_map=defaultdict(list)
    for r in inv:
        if r["coverage"] in {"full","preview"} and r["path"].endswith(".md"):
            path_map[str(Path(r["path"]).parent)].append(r["path"])
    results=[]
    selected = json.loads((R/"evidence/final_inventory.json").read_text())["full_scope_shard_index"]
    for source in selected:
        rs=rd(R / source["directories"])
        if not rs:continue
        base=rs[0]["path"]
        if rs[0]["scope"]=="project_support" and not base.endswith("p15_20261122"):continue
        for q in rs:
            d=q["path"]
            if d!=base and not re.match(r"^P\d+|^(?:I|J|K|Q|N|D)\d+_|^p1[0-9]_2026",Path(d).name,re.I):continue
            names=set(path_map[d]+path_map[d+"/reports"]+path_map[d+"/manifests"]+path_map[d+"/config"]+path_map[d+"/configs"])
            names=sorted(names,key=lambda n:(not bool(re.search(r"decision|readme|protocol|status",n,re.I)),n))
            paths=[]
            for name in names[:12]:
                with (DXL/name).open(errors="replace") as stream:
                    paths.append((name,stream.read(32_768).splitlines()))
            declared_date, declared_date_source = excerpt(paths, r"(?:实验日期|开始时间|运行日期|started|date).{0,30}20\d{2}[-/]\d{2}[-/]\d{2}")
            s=dict(q,experiment_name=Path(d).name,date_value=declared_date,date_source=declared_date_source,
                   date_basis="reported date; recorded directory mtime is independent",
                   domain="MTP/Transformer" if re.search(r"mtp|transformer",d,re.I) else
                    ("重建/数值" if re.search(r"gfn|nequip|reconstruct|sli2cry",d,re.I) else
                    ("约束/搜索" if re.search(r"constrain|search|pgcd|branch",d,re.I) else UNKNOWN)),
                   report_sources="|".join(k for k,_ in paths),review_depth="文档证据定位，非人工逐机制")
            for key,pattern in FIELDS.items():
                s[key],s[key+"_source"]=excerpt(paths,pattern)
            results.append(s)
    wr(R/"P371_All_Experiment_Directories.csv",results)
    return results

def main():
    inv = []
    file_categories, file_types = Counter(), Counter()
    with (R/"P371_File_Audit_Manifest.csv").open(newline="") as source, \
            (R/"P371_Checkpoint_Registry.csv").open("w",newline="") as weights, \
            (R/"P371_Data_Registry.csv").open("w",newline="") as datasets:
        reader = csv.DictReader(source)
        ck_writer = csv.DictWriter(weights,reader.fieldnames)
        data_writer = csv.DictWriter(datasets,reader.fieldnames)
        ck_writer.writeheader()
        data_writer.writeheader()
        for item in reader:
            file_categories[item["coverage"]] += 1
            file_types[item["kind"]] += 1
            if item["kind"] == "checkpoint":
                ck_writer.writerow(item)
            if item["kind"] in {"data_binary","structure","structured_text"}:
                data_writer.writerow(item)
            if item["path"].endswith(".md") and item["coverage"] in {"full","preview"}:
                inv.append(item)
    directory=dir_join(inv)
    a=rd(OLD/"P370_Historical_Stop_Reassessment.csv")
    raw=[]
    todo=[]
    context_cache = {}
    for v in a:
        t=v["original_status"]
        if "STOP" in t or t in {"NO_GO","INCONCLUSIVE","CONDITIONAL_GO","ENGINEERING_ONLY","BUDGET_LIMITED","DATA_BLOCKED","HARDWARE_BLOCKED","GO"}:
            old_path=DXL/v["source"]
            line=v["excerpt"]
            prefix=""
            if old_path.suffix==".md":
                try:
                    if old_path not in context_cache:
                        with old_path.open(errors="replace") as handle:
                            context_cache[old_path] = handle.read(220_000).splitlines()
                    source = context_cache[old_path]
                    k=int(v["line"])-1
                    prefix=" ".join(s.strip() for s in source[max(0,k-1):k+5] if s.strip() and not s.count("|")>4)
                except (OSError, ValueError):pass
            tag, basis=classification(line if line.startswith("|") else line+" "+prefix)
            raw.append(dict(stage=v["stage"],direction=v["direction"],status=t,category=tag,
                            evidence=prefix[:420] or line,source=v["source"],line=v["line"],review=basis,provenance="P370 cached decision, local context re-read"))
        if "NOT_RUN" in t or "BLOCKED" in t or "LIMITED" in t:
            todo.append(v)
    for row in rd(OLD/"P363_Named_Direction_Reassessment.csv"):
        tag,basis=classification(row["original_status"]+" "+row["reason_evidence"])
        raw.append(dict(stage=row["campaign"],direction=row["id"]+" "+row["name"],status=row["original_status"],
                        category=tag,evidence=row["reason_evidence"],source="slices_inverse_generation/experiments/"+row["source"],line="",review=basis))
    mapped = {(r["source"], str(r["line"]), r["status"]) for r in raw}
    for row in inv:
        name = row["path"]
        if row["coverage"] not in {"full","preview"} or not name.endswith(".md"):
            continue
        if not re.search(r"decision|reassessment|status|淘汰|否决|裁决", Path(name).name, re.I):
            continue
        try:
            path = DXL / name
            with path.open(errors="replace") as stream:
                lines = stream.read(150_000).splitlines()
        except OSError:
            continue
        for i, line in enumerate(lines, 1):
            match = CODE.search(line)
            if not match or "|" not in line and not re.search(r"^#|^\*\*|裁决|决定|结论|^[-*]", line):
                continue
            verdict = re.sub(r"[ -]+", "_", match.group(0))
            if verdict in {"GO"} or (name, str(i), verdict) in mapped:
                continue
            direction = str(path.parent.relative_to(DXL))
            evidence = " ".join(lines[i-1:min(i+4,len(lines))])[:420] if "|" not in line else line.strip()
            tag, basis = classification(evidence)
            if "NOT_RUN" in verdict or "BLOCKED" in verdict or "LIMITED" in verdict:
                todo.append(dict(stage=row["root"], direction=direction, original_status=verdict,
                                 reclassification=tag, reassessment=basis,
                                 source=name, line=i, excerpt=evidence))
            raw.append(dict(stage=row["root"],direction=direction,status=verdict,category=tag,
                            evidence=evidence,source=name,line=i,review=basis,provenance="new pattern match from decision/status documents"))
            mapped.add((name, str(i), verdict))
    wr(R/"P371_Historical_Stop_Classification.csv",raw)
    wr(R/"P371_Untested_Experiments.csv",todo)
    with (R/"evidence/coverage.json").open("w") as f:
        json.dump(dict(files=file_categories,types=file_types,directories=len(directory),
             raw_verdict_rows=len(raw),untested_rows=len(todo),categories=Counter(r["category"] for r in raw)),f,indent=2,ensure_ascii=False)
if __name__=="__main__":main()
