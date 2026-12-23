"""Render matched selector contrasts and fixed-budget sensitivity."""
import csv
import json
from pathlib import Path
from collections import defaultdict

H=Path(__file__).resolve().parents[1]
def read(name):
    with (H/"data"/name).open() as f:
        return list(csv.DictReader(f))

def w(name,s):
    (H/f"P118_{name}.md").write_text(s.strip()+"\n")

def table(rows,keys,formats):
    lines=["| "+" | ".join(keys)+" |","|"+"---|"*len(keys)]
    for r in rows:
        vals=[fmt(r[k]) for k,fmt in zip(keys,formats,strict=True)]
        lines.append("| "+" | ".join(vals)+" |")
    return "\n".join(lines)

def text(x):
    return str(x)
def dec(x):
    return f"{float(x):.5f}" if x else "—"
def delta(x):
    return f"{float(x):+.5f}" if x else "—"
def pc(x):
    return f"{float(x):.2%}" if x else "—"
def ci(x):
    y=json.loads(x)
    return f"[{y[0]:+.5f},{y[1]:+.5f}]"

effects=read("ablation_effects.csv")
summary=read("budget_sensitivity.csv")
receipt=json.loads((H/"data/replay_receipt.json").read_text())
a=[r for r in effects if r["decode"]=="C2" and r["metric"] in ("valid","unique_ratio","geometry","joint","used_fraction")]
ab=table(a,("cohort","component","metric","n_targets","delta","ci95"),(text,text,text,text,delta,ci))
b=[r for r in summary if r["selector"] in ("D2","D4") and r["decode"]=="C2"]
s=table(b,("cohort","R","selector","pools","valid","unique_ratio","geometry","joint","fallback_rate","selector_microsecond"),
            (text,text,text,text,pc,pc,dec,pc,pc,dec))
w("D4_Ablation_Audit",f"""# D4 五种选择流程及组件

P111 的 D2、D3 和 D4，P112 的跨基座，P113 的训练×选择，P115 的四臂已支持同池对比。历史组合没有完整拆分 D4 的过滤、锚点、MaxMin 与回退。本轮在全部可用 P115/P116 MLE 同池按固定程序重放，P113 的 MLE+C2 池已经作为 P115 的组成部分纳入，避免重复计数。历史 P112/P113 的非 MLE 仍作为任务适用范围的不同训练对照。

主表用 C2、K8、R3。五条核心流程为 D2、过滤随机、过滤锚点后随机、过滤锚点＋MaxMin 无回退、完整 D4。为隔开比较中的质量排序变化，过滤额外用同随机排列的未过滤选择作诊断。每个随机流程 16 个同 RNG 排列。可靠的对比单位为目标块；比例差 0.01 等于 1pp，指纹距离原量纲。每个不满槽位仍留 R 分母；回退差同时改变填满率和池外质量，而质量护栏仍按原冻结 D4 与 D2 的部署差评价。

{ab}

选用首次通过的冻结正式 D4，未根据本表更改组件或 R。无回退的合格项已用尽时删去回退会降低填满率；回退是否增加实际有效、唯一性和几何距离可从本表并列判断。此处是既有池的选择因果对照，不能估计在线换生成器或其他分布后的效应。全部 C0/各质量指标及 CPU 计时见 [完整配对表](data/ablation_effects.csv) · [逐池](data/by_pool.csv)。
""")
w("D4_Budget_Sensitivity",f"""# 固定候选预算下的输出槽敏感性

K 维持 8，所有方法严格共享同一池、同一个结构指纹和预测收据。R=1、2、3、4 四点均可复算。主表展示 C2 池；C0 与诊断流程另见 CSV。R=1 没有成对距离，按旧占位约定记 0。唯一率分母是 R 个输出槽，跨 R 比绝对唯一量可用比例×R。所有选择耗时是同机索引步骤均值，排除生成、端点评价和指纹构建。

{s}

CPU 回放 {receipt['CPU_s']:.2f} 秒，0 GPU·h、0 模型前向、0 新 CIF。该结果只说明池内的预算敏感性，不改变正式 R=3。样本与选择没有新的配对生成，独立目标身份仍按 P116 定义。

[原始全指标](data/budget_sensitivity.csv) · [候选池哈希清单](data/replay_receipt.json)。
""")
w("Missing_Evidence","""# P118 未识别及不扩大边界

- 已有 C1/N1 能分开识别 EOS 规则及节点上限；闭合预算净差、仅动态端点差与二者的交互缺少独立对照。若评审要求逐一因果拆分，在独立 Validation 上从 C2 各撤一次并保持冻结权重、共同原生安全失败规则、相同请求；当前主张限整策略。
- C2 多样性损失曾在自由组成出现，不把固定组成 D4 的距离改善视作跨组成多样性已恢复。
- D4 拆分共用候选池与同一个分数、距离和代理，无法回答新的生成分布。不同 R 比例受等数学分母的离散性限制；选择回退的槽填满效应与可用比例分报。
- MaxMin、缓存与 B2 调度已有算法先例，速度由硬件负载和端点后端决定。独立势/DFT 的目标不由复杂度推导或代理非劣效替代。
- 未新增训练。P118 无需额外 GPU，未访问最终 Test 调参。对重放的多路径，所有区间作为描述性证据。
""")
