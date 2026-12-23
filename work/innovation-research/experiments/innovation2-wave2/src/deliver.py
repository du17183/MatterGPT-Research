"""Build the second-wave decision tables from verified live results."""
import csv
import json
from pathlib import Path
import statistics
import sys


def tsv(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter="\t"))


def panel(audit,prefix,baseline,mode,count):
    runs=audit["runs"]
    ratios=[]
    lines=[]
    counts=[]
    for i in range(1,count+1):
        left=f"{prefix}-live-{i}-{baseline}"
        right=f"{prefix}-live-{i}-{mode}"
        cmp=audit["comparisons"][f"{left}__{right}"]
        old=runs[left]
        new=runs[right]
        assert cmp["quality_equal"] and old["full"] and new["full"]
        assert old["reasonable_unique"]==new["reasonable_unique"]
        k=cmp["throughput_ratio"]
        ratios.append(k)
        counts.append(cmp["total_requests"])
        lines.append(f"| {i} | {cmp['total_requests']} | {old['reasonable_unique']} | {old['total_s']:.2f} | "
                     f"{new['total_s']:.2f} | {old['cifs_min']:.2f} → {new['cifs_min']:.2f} | +{k-1:.1%} |")
    return lines,ratios,counts


def main(root):
    candidate=tsv(root/"config/051-100.tsv")
    notes=tsv(root/"config/assessment.tsv")
    assert [int(r["id"]) for r in candidate]==list(range(51,101))
    assert [int(r["id"]) for r in notes]==list(range(51,103))
    assert all(not r.get("evidence") or (root/r["evidence"]).is_file() for r in notes)
    audit=json.loads((root/"reports/pipeline_audit.json").read_bytes())
    assert audit["primary_gates"]["101"]["passed"] and not audit["primary_gates"]["052"]["passed"]
    first,m1,n1=panel(audit,"101","stream-d4-cold","stream-d4-warm",3)
    second,m2,n2=panel(audit,"102","pool-d4-warm","stream-d4-warm",2)
    doc=root/"reports"
    context=doc/"Second_Innovation_Method.md"
    context_body=context.read_text()
    header=["", "| 组 | 请求数 | 合理唯一 CIF | 对照秒数 | 逐项方法秒数 | 合理唯一 CIF/min | 提升 |",
            "|---:|---:|---:|---:|---:|---:|---:|"]
    body=(context_body.replace("{FIRST}", "\n".join([*header,*first]))
          .replace("{SECOND}","\n".join([*header,*second]))
          .replace("{MEDIAN}",f"{statistics.median(m1)-1:.1%}")
          .replace("{SUM}",str(sum(n1)+sum(n2))))
    (doc/"Second_Innovation.md").write_text(body)
    by={x["id"]:x for x in candidate}
    lines=["# 051–100 的复现与筛选结果","",
           "50 项均已有相应在线实验、真实训练、结构先导、公开基准或轨迹回放记录。局部机制、公开基准和原论文全链路复现的不同范围在每行保留。101、102 是这一轮之后新增的验证。","",
           "| 编号 | 候选 | 完成内容 | 结果 |","|---|---|---|---|"]
    for x in notes:
        c=by.get(x["id"],{"name":"候选级派工与常驻筛选" if x["id"]=="101" else "两侧 D4 都常驻的派工消融","reference":""})
        literature=f" · [文献]({c['reference']})" if c["reference"] else ""
        evidence=f" [证据](../{x['evidence']})" if x["evidence"] else ""
        lines.append(f"| {x['id']} | {c['name']} | {x['state']} | {x['finding']}{evidence}{literature} |")
    (doc/"Wave2_Results.md").write_text("\n".join(lines)+"\n")
    print("50 wave entries and 2 followups checked.",len(first),len(second))


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
