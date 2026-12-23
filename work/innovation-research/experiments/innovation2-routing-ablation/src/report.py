"""Assemble the nested ablation, the independent gate and the cost-model receipts."""
import json
from pathlib import Path

EXP=Path(__file__).resolve().parents[1]
RAW=EXP/"raw"
ARM={
    "fixed":"固定共享快版",
    "s1n3":"前缀分层、3 条提议",
    "native6":"6 选 3、原生检查排序",
    "s0n6g0":"6 选 3、原生和周期秩排序",
    "s1n6g0":"前缀分层、6 选 3、周期秩排序",
    "s0n6g1":"6 选 3、周期秩排序和图去重",
    "s1n6g1":"原创新点 2 方案",
    "latency":"原方案＋B3 成本排序",
}
FACTORS={"S":"同前缀分层","R":"六选三（原生与周期秩排序）","G":"周期图去重"}


def load(name):
    p=RAW/name
    return json.loads(p.read_bytes()) if p.exists() else {}


def delta(x):
    return "不可计算" if x is None else f"{x:+.2f}%"


def table(summary,keys):
    lines=["| 方法 | 合理唯一 CIF | D4 选中唯一 | B3 入口原生通过 | GPU 提议数 | 全程 s | CIF/min |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for arm in keys:
        s=summary[arm]
        lines.append(f"| {ARM[arm]} | {s['reasonable_unique']} | {s['d4_unique']} | "
                     f"{s['selected']['native_valid']} | {s['proposal']['rows']} | "
                     f"{s['total_s']:.2f} | {s['cifs_min']:.2f} |")
    return lines+[""]


def ablation_lines(a):
    lines=["## 前缀分层、六选三与周期图去重消融","",
           "三组各 8 个新组成，每臂每组 24 个 B3 槽。三份权重各运行一组。"
           "比较包括同前缀分层、六选三和周期图去重六种有效组合。"
           "六选三以原生检查和周期秩优先，去重条件在此基础上改变图键排序。"
           "三条提议对应三个槽时，所有提议均入选。额外设置只按原生检查排序的六选三臂，以度量周期秩的作用。",
           "",
           "将图去重放在六选三之后，得到三种有效的因素启用顺序。"
           "分别在三条路径计算每个因素加入前后的差值，再取平均。三个值的和等于完整方案和主基线的差值。"
           "这是对本次受限消融的归因计算，配对原始单元也一并保留。"
           " [带顺序约束的 Shapley 归因](https://proceedings.neurips.cc/paper/2020/hash/0d770c496aa3da6d2c3f2bd19e7b9d6b-Abstract.html)",
           ""]
    if not a.get("complete"):
        return lines+["消融区组仍在运行。",""]
    z=a["totals"]
    lines+=table(z,("fixed","s1n3","native6","s0n6g0","s1n6g0","s0n6g1","s1n6g1"))
    d=a["decomposition"]
    lines+=["| 因素 | 分配到的 CIF/min 增量 | 分配到的 D4 唯一数增量 | 分配到的壁钟增量 s |",
           "| --- | ---: | ---: | ---: |"]
    for label,name in FACTORS.items():
        lines.append(f"| {name} | {d['cifs_min'][label]:+.2f} | {d['d4_unique'][label]:+.2f} | {d['total_s'][label]:+.2f} |")
    graph=a["conditional_graph_gain_cifs_min"]
    lines+=["",f"单独关闭图去重时，有分层与无分层两种条件下，去重新增的吞吐分别为 "
        f"{graph['with_prefix']:+.2f} 和 {graph['without_prefix']:+.2f} CIF/min。"
        f"无分层时，在原生优先的六选三上加入周期秩排序，吞吐变化 "
        f"{a['rank_effect_cifs_min_no_prefix']:+.2f} CIF/min。"
        f"六选三和周期图去重均已启用时，再打开前缀分层的边际变化为 "
        f"{z['s1n6g1']['cifs_min']-z['s0n6g1']['cifs_min']:+.2f} CIF/min。",""]
    return lines


def independent_lines(d):
    lines=["## 独立区组与 10% 门槛","",
      "48 个独立新组成，按六组分配，每组 8 个。三份冻结权重各运行两组，每组使用独立随机带。"
      "消融第一组完成后、独立复验开始前加入仅前缀分层臂。组成、权重、随机带及门槛沿用原封存。"
      "主指标覆盖进程冷启动、GPU 提议、原生检查、P96/B3、两个属性代理和最后一次 D4。"
      "每组使用合理唯一 CIF 数除以实际交付时间。",""]
    if not d.get("blocks"):
        return lines+["确认试验正在执行。",""]
    lines+=["| 区组 | 基线唯一 CIF | 仅分层唯一 CIF | 原方案唯一 CIF | 成本排序唯一 CIF | 基线 s | 仅分层 s | 原方案 s | 成本排序 s | 仅分层相对增益 | 原方案相对增益 | 成本排序相对增益 |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    cells=("fixed","s1n3","s1n6g1","latency")
    for name,b in d["blocks"].items():
        s=b["stats"]
        quantities=" | ".join(str(s[k]["reasonable_unique"]) for k in cells)
        clocks=" | ".join(f"{s[k]['total_s']:.2f}" for k in cells)
        gains=" | ".join(delta(b["throughput_gain_pct"][k]) for k in cells[1:])
        lines.append(f"| {name.upper()} | {quantities} | {clocks} | {gains} |")
    lines.append("")
    if d["complete"]:
        lines+=table(d["totals"],cells)
        if "cost_route_changes" in d:
            orig,variant=(d["totals"][k]["reconstruction_cpu_s"] for k in ("s1n6g1","latency"))
            lines.extend([f"在相同的六条提议上，成本优先版替换 {d['cost_route_changes']} 个 B3 槽的入选提议。"
                          f"原方案与成本排序方案累计重构进程 CPU 时间为 {orig:.2f} 和 {variant:.2f} 秒。"
                          "吞吐验收仍使用包含调度和下游工作的端到端壁钟。",""])
        for arm in cells[1:]:
            a=d["effects"][arm]
            ci=a["bootstrap_ci"]
            pass_count=sum(bool(v["passes"][arm]) for v in d["blocks"].values())
            lines.append(f"- {ARM[arm]}合并吞吐变化 {a['pooled_pct']:+.2f}%，"
                         f"达标区组 {pass_count}/{len(d['blocks'])}，最低区组 {a['min_block_pct']:+.2f}%。"
                         f"配对区组重采样区间为 [{ci[0]:+.2f}%, {ci[1]:+.2f}%]。")
        lines.append("")
    return lines


def main():
    a=load("ablation-audit.json")
    d=load("independent-audit.json")
    cost=json.loads((EXP/"config/cost-model.json").read_bytes())
    if not d.get("complete"):
        status="固定共享快版的独立确认正在运行。"
    else:
        winners=[ARM[k] for k,v in d.get("passes",{}).items() if v]
        status=("逐组通过 10% 门槛的方案为"+"、".join(winners)+"。" if winners
                else "本轮各方案均未达到相对固定共享快版的逐组 10% 门槛。")
    out=["# 创新点 2 的固定共享快版对照与消融","",status,"",
         "创新点 2 采用周期图感知的协同解码与候选路由。全部对照使用同一 RTX 4090、相同 CPU 核、"
         "并行原生校验、冻结 C2 与 B3。同一组成的各臂保留三个 B3 槽。R3 暂缓。","",
         "新增成本排序方案以周期图大小、边和周期拓扑统计量估计 B3 处理时间，"
         "在同等原生有效性、周期秩和去重条件下优先重构估计处理时间较短的提议。"
         f"模型由 {cost['n']} 条已有重构收据拟合，分组成交叉验证的同目标候选对排序正确率为 "
         f"{100*cost['within_target_pair_order_acc'][0]:.1f}%。在同一组的排序判断上存在较大不确定性。",""]
    out+=ablation_lines(a)+independent_lines(d)
    out+=["## 可核验记录","",
          "- [新组成和权重随机带封存](../config/external-seal.json)",
          "- [消融原始审计](../raw/ablation-audit.json)",
          "- [独立区组原始审计](../raw/independent-audit.json)",
          "- [成本模型与历史收据 SHA](../config/cost-model.json)",
          "- [冻结实施配方](../config/SEALED_SHA256SUMS)",
      "- [复现命令](reproduction.md)",""]
    supplement=EXP.parent/"innovation2-routing-diverse-select/reports/diversity-routing.md"
    if supplement.exists():
        out.append("- [多样性排序追加复验](../../innovation2-routing-diverse-select/reports/diversity-routing.md)")
    if (EXP/"reports/paired-effects.png").exists():
        out.append("- [消融与区组吞吐图](paired-effects.png)")
    (EXP/"reports/routing-ablation.md").write_text("\n".join(out))


if __name__=="__main__":
    main()
