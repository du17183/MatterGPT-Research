"""Generate audit tables without promoting literature checks to experiments."""
import csv
from pathlib import Path

root=Path(__file__).resolve().parents[2]
tables=(
("innovation2-wave3", "103-152", [
    ([103,112],"GPU 训练、自由生成及完整评估","raw/103-confirm-quality.json","局部线性头完成配对完整流程；结合结构产出、联合代理命中和独立指标判断。"),
    ([104,105,106,107,108,109,110,111,113,114,115,116],"GPU 训练与持出预测","raw/103-116-pilot-b/pilot.json","比较真实冻结隐状态、共享状态、动作消融和可学习权重。"),
    ([117,118,119,120],"GPU 自由生成和耗时","raw/117-120-runtime/results.json","逐条对齐词元和状态；规模变化时速度有交叉。"),
    ([121,122,123,124],"GPU 独立持出与切换消融","raw/121-124-routed-holdout/results.json","切换和紧缩可行。先导持出上恒定融合总时间领先动态切换。"),
    ([125,128,137,138,139,140,141,142,143,144,145,146,147,148,149,150,151,152],"文献和历史实验核查","reports/literature.md","候选表记录近邻、先例、强对照及后续实测约束。"),
    ([126,130,131,132,133,134,136],"真实轨迹机会核查","raw/126-136-trace-corrected.json","估算机会和可行支持，记录已有实现与新增机制的边界。"),
    ([127],"GPU 逐词元一致复测","raw/127-certified-sampler/results.json","当每行支持不超过 K 时跳过 Top-K，实测零差分。"),
    ([129],"CPU 公式与预算边界","raw/126-136-trace-corrected.json","实际和临界预算掩码集合一致；P282 为历史强近邻。"),
    ([135],"真实轨迹因果回放","raw/126-136-trace-corrected.json","对比原始和相位 n-gram 的四种历史长度，目标模型投机验证待定。"),
]),
("innovation2-wave4", "153-202", [
    (range(153,160),"GPU 自由生成与 P96/D4","raw/153-160-generation/results.json","同请求预算实际生成，逐请求结构证据见 153-pilot-p96 目录。"),
    ([160],"理论和合成实验","raw/160-162-contract-closed-form.json","同分布组内系统分层达到整数计数的分类碰撞下界。"),
    ([161],"理论、GPU 实际生成与 P96/D4","reports/pairwise_optimality.md","不同分布下最小动作碰撞的线性公式及端点实测。"),
    ([162],"理论和独立断点验证","raw/160-162-contract-closed-form.json","与类别碰撞的普适下界和圆周断点穷举逐组核验。"),
    (range(163,203),"机制与对照设计","config/153-202.tsv","先列出实验及强对照，保留给后续阶段。"),
])
)

for name, ids, records in tables:
    folder=root/name
    grades={i:(phase, evidence, text) for indexes,phase,evidence,text in records for i in indexes}
    with (folder/"config"/f"{ids}.tsv").open() as f:
        rows=list(csv.DictReader(f,delimiter="\t"))
    assert len(rows)==len(grades)==50
    with (folder/"config"/"assessment.tsv").open("w") as f:
        csvout=csv.writer(f,delimiter="\t",lineterminator="\n")
        csvout.writerow(("编号","本地机制","验证层级","证据","判读"))
        for row in rows:
            number=int(row["编号"])
            csvout.writerow((number,row.get("本地机制") or row["机制"],*grades[number]))
