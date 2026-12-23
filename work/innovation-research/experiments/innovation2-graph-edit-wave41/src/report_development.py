"""Render gated test and decision reports from archived evidence only."""
from collections import Counter
from math import ceil

from periodic import ROOT,read


def write(name,lines):
    (ROOT/"reports"/name).write_text("\n".join(lines)+"\n")


def pct(a,b):
    return f"{100*(a/b-1):+.2f}%"


def main():
    test=read(ROOT/"raw/w41e-evaluation.json")
    if not (ROOT/"raw/development-evaluation.json").exists():
        raise SystemExit("No complete W41-F result to report")
    data=read(ROOT/"raw/development-evaluation.json")
    p=data["pooled"]
    base,edit,a=p["a0"],p["a2"],p["a3"]
    routing=read(ROOT/"raw/editor-routing-diagnosis.json")
    q0=ceil(105*base["unique"]/100)
    q2=ceil(103*edit["unique"]/100)
    q90=95/100*base["throughput"]
    status=data["verdict"]
    labels=dict(a0="A0 原六候选",a1="A1 W40 交叉",a2="A2 高频单边编辑",a3="A3 学习式单边编辑",fixed="固定共享快版")
    lines=[
        "# W41-F 冻结端到端开发复验", "",
        "24 个新组成，每个组成两个配对种子，分三个开发组六次配对冷进程。五个臂共 30 次独立冷启动，主对照 576 槽，加固定共享快版共 720 槽。A0/A1 六条完整生成。A2/A3 四条完整生成，两个编辑槽以相同四条前缀样本结果、相同位置与种子生成，日志逐项核对四条完整候选一致。每个编辑槽一次提案，失败回退为对应原候选，不追加生成或 B3。固定共享快版使用原三候选。",
        "",
        "| 方法 | 合理 CIF | 合理唯一 CIF | 三槽有效利用 | 满交付组成/48 | 形成能命中 | 带隙命中 | 组合平均三维距 | 候选规范图重复 | 完整秒数 | CIF/min |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k,v in p.items():
        lines.append(f"| {labels[k]} | {v['reasonable']} | {v['unique']} | {v['rate']:.2%} | {v['all_three']} | "
                     f"{v['eform_hits']}/{v['reasonable']} | {v['gap_hits']}/{v['reasonable']} | "
                     f"{v['three_dimensional_pair_mean']:.4f} | {v['graph_duplicates']}/{v['graph_native']} | "
                     f"{v['seconds']:.3f} | {v['throughput']:.2f} |")
    lines+=["","按已复核的每个冷进程起点至最后一个 D4 进程完成计时。原评估链的交付时间戳同时留档。池内三维距离使用冻结评价矩阵，仅在同组成同种子合理 CIF 间取配对平均。唯一交付量和合理性以冻结 D4 定义核算。属性命中分母为该臂合理 CIF 总数，联合属性匹配类另列在原始汇总。",
            "","| 方法 | 明确尝试的单边槽 | 合法编辑 | 编辑进 B3 | 原模型新 Token | 原模型逻辑批前向 | W40 整段 KV 重放 | 编辑器批前向 | 编辑内容推理秒 | 编辑流程秒 |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for k,v in p.items():
        lines.append(f"| {labels[k]} | {v['editor_attempts']} | {v['editor_accepted']} | {v['editor_b3']} | "
                     f"{v['generated_tokens']} | {v['main_forward_batches']} | {v['prefix_refill_calls']} | "
                     f"{v['editor_batches']} | {v['editor_inference_s']:.4f} | {v['editor_total_s']:.4f} |")
    lines+=["","编辑流程秒包括特征、模型或频率排序、规范图判断与校验。批前向是同一时钟上的模型批调用，非每候选独立调用。多个并发阶段有重叠。逐组成表附完整 D4 与生成、B3 工作量。","",
             "| A3 比较 | 新增合理三维匹配类 | 来自 A3 编辑槽 | 丢失基线类 | 未决匹配 | 交付相对变化 | 组成聚类 95% 区间 | 吞吐相对变化 |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for k in ("a0","a1","a2"):
        v=data["cross"][k]
        ci=data["confidence"][k]["relative_pct"]
        lines.append(f"| {labels[k]} | {v['new']} | {v['new_from_edited_slots']} | {v['lost']} | {v['unknown']} | "
                     f"{pct(a['unique'],p[k]['unique'])} | [{ci[0]:+.2f}%, {ci[1]:+.2f}%] | {pct(a['throughput'],p[k]['throughput'])} |")
    lines+=["",f"A3 有 {routing['edited_candidates']} 条通过完整校验并改变周期图的替换，固定路由仅将 {routing['edited_in_b3']} 条投入 B3。{routing['edited_pools']} 个有合法编辑的池中，{routing['all_three_original']} 个的三个 B3 槽全由原候选占用。这项观察量化了本次可学习编辑在现有路由里的实际曝光。", "", "三维匹配按在同一组成、相同种子重构得到的合理结构，用冻结双向 E3。非一致结果留作 UNKNOWN。相对变化区间以 24 个组成为重抽样单位，同一组成的两个种子一起重抽样，20,000 次。",
            "","| 开发组 | 种子 | A0 合理/唯一 | A2 合理/唯一 | A3 合理/唯一 | 固定版 CIF/min | A3 CIF/min | A3 相对固定版 |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for group,seed in sorted({(r["group"],r["seed"]) for r in data["runs"]}):
        v={r["arm"]:r for r in data["runs"] if (r["group"],r["seed"])==(group,seed)}
        fields=[f"{v[k]['valid']}/{v[k]['unique']}" for k in ("a0","a2","a3")]
        lines.append(f"| {group} | {seed} | {' | '.join(fields)} | {v['fixed']['throughput']:.2f} | "
                     f"{v['a3']['throughput']:.2f} | {pct(v['a3']['throughput'],v['fixed']['throughput'])} |")
    lines+=["","这些组六个冷进程配对均来自开发面板。正式六组持出未运行。","",
            "[逐组成结果](W41F_Per_Composition.csv) · [逐组、种子、护栏及区间](../raw/development-evaluation.json) · [跨臂原始 E3 匹配](../raw/cross-arm-results.json)"]
    write("W41F_End_to_End_Evaluation.md",lines)
    lines=[
        "# W41 最终开发决策","",
        f"**{status}。** A3 合理唯一交付 {a['unique']}，相对 A0 {base['unique']} 为 {pct(a['unique'],base['unique'])}，"
        f"相对同预算人工编辑 A2 {edit['unique']} 为 {pct(a['unique'],edit['unique'])}。"
        f"A3 冷启动到最后 D4 为 {a['throughput']:.2f} CIF/min，相对 A0 {pct(a['throughput'],base['throughput'])}，"
        f"相对固定共享快版 {pct(a['throughput'],p['fixed']['throughput'])}。","",
        "| 预注册门槛 | 实测 | 判定 |",
        "|---|---|---|",
    ]
    decision=dict(
        against_a0=("交付相对 A0 至少 +5%",f"{a['unique']}，至少 {q0}"),
        against_a2=("交付相对 A2 至少 +3%",f"{a['unique']}，至少 {q2}"),
        throughput=("吞吐至少为 A0 95%",f"{a['throughput']:.2f}，至少 {q90:.2f} CIF/min"),
        reasonable=("合理 CIF 总数",f"{base['reasonable']}→{a['reasonable']}"),
        quality_by_seed=("两套配对种子合理 CIF 数", "。".join(f"第 {int(j)+1} 套 {v['a0']['reasonable']}→{v['a3']['reasonable']}" for j,v in sorted(data["seeds"].items(),key=lambda z:int(z[0])))),
        properties=("冻结属性命中",f"形成能 {base['eform_rate']:.2%}→{a['eform_rate']:.2%}，带隙 {base['gap_rate']:.2%}→{a['gap_rate']:.2%}"),
        structure_quality=("合理联合属性唯一数",f"{base['joint_unique']}→{a['joint_unique']}"))
    for k,passed in data["gates"].items():
        title,value=decision[k]
        lines.append(f"| {title} | {value} | {'通过' if passed else '未通过'} |")
    syn=test["results"]["synthetic"]
    lines+=["",
            f"模型在独立数据上超过随机和高频边，但原 MatterGPT 的受限重生成仍更擅长恢复原边，"
            f"T1 {syn['mattergpt']['edge_1']}/{syn['mattergpt']['n_1']}。编辑器 {syn['editor']['edge_1']}/{syn['editor']['n_1']}。"
            "人工掩码分布与真实生成差异存在，等价键变化只能证明图层变动。真实三维增减和完整吞吐以 W41-F 为准。",
            "", ("当前单边编辑原型归档，创新点 2 未验收。不扩大模型、编辑次数、训练或重构预算。"
                 if status=="STOP" else "本开发结果须经独立确认和原正式六组验收再定。"),
            "", "原 W40 结论保持 STOP，R2 版本与冻结检查通过，R3 暂缓。正式验收仍须六个独立组分别相对固定共享快版严格超过 10%，并同时通过质量护栏。本轮正式六组未执行。",
            "", "[训练报告](W41E_Training_Report.md) · [端到端结果](W41F_End_to_End_Evaluation.md) · [复现命令](W41_Reproduction_Commands.md)"]
    write("W41_GO_STOP_Decision.md",lines)
    if status=="STOP":
        write("W41G_Ablation_Report.md",["# W41-G 进一步消融","",
            "**NOT RUN。** W41-F 的开发判定为 STOP。A2 与 A3 的同预算比较已完成，作为可学习边内容的直接对照。本轮没有增加学习式位置头、双边操作、单向注意力变体、图嵌入变体、采样变体或扩大训练。","",
            "[开发判定](W41_GO_STOP_Decision.md)"])
    print(status)


if __name__=="__main__":
    main()
