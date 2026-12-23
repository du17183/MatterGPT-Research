"""Render W42 decisions from measured development receipts."""
from locations import ROOT,read

LABELS=dict(a0="A0 原六候选",a1="A1 W40 交叉",a2="A2 W41 学习编辑",a3="A3 冻结教师",a4="A4 冻结教师＋一槽保留")


def pct(a,b):
    return f"{100*(a/b-1):+.2f}%"


def report(name,lines):
    (ROOT/"reports"/f"{name}.md").write_text("\n".join(lines)+"\n")


def render():
    evidence=read(ROOT/"raw/development-evaluation.json")
    arms=evidence["pooled"]
    base=arms["a0"]
    a,b=arms["a3"],arms["a4"]
    detail=[
        "# W42-E RTX 4090 端到端开发验证", "",
        "24 个独立新组成、两个配对随机 seed，全部 30 个冷启动进程完成。每个臂 48 个组成与 seed 池、每池六个最终候选、三个冻结 B3 槽，五臂合计 720 个槽。A0 和 A1 完整生成六个候选。A2/A3/A4 每池使用相同四条完整候选、相同两处编辑位，新增候选只占两个槽。A1 复用 W40 的真实 A1 片段交叉实现。A2 加载冻结 W41 checkpoint。A3 和 A4 的提议、原生状态、新边、回退、实际教师前向和随机带检查全部配对一致，A4 只有选择策略变更。",
        "",
        "| 方法 | 合理 CIF | 合理唯一 CIF | 编辑入 B3 | 编辑合理 CIF | 编辑 D4 匹配类 | 候选图键重复 | 形成能／带隙命中率 | 冷机到 D4 秒数 | CIF/min |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm,r in arms.items():
        detail.append(f"| {LABELS[arm]} | {r['reasonable']} | {r['unique']} | {r['edited_slots']} | "
                      f"{r['edited_reasonable']} | {r['edited_unique_representatives']} | {r['graph_duplicates']}/{r['graph_native']} | "
                      f"{r['eform']:.2%}／{r['gap']:.2%} | {r['seconds']:.3f} | {r['throughput']:.2f} |")
    detail+=["","分母为真实最后一个 D4 结束减冷进程时钟起点。图键重复分母是原生通过的提议。编辑 D4 匹配类由被选中的合理结构按实际 D4 顺序去重。每个对照共 144 个 B3 槽，保持冻结属性与合理性实际评价。",
             "",
             "| 方法 | 完整原模型 Token 动作 | 主干逻辑批前向 | 交叉整前缀调用 | 教师动作／前向 | 原前缀复用 | 编辑预测／总流程秒 | B3 服务秒 |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for arm,r in arms.items():
        cache=f"{r['reused_prefix_tokens']}/"+str(r["reused_prefix_tokens"]+r["repeated_prefix_tokens"])+f"（{r['reused_fraction']:.2%}）" if r["teacher_forward"] else "不适用"
        forward=f"{r['generated_editor_tokens']}／{r['teacher_forward']}" if r["teacher_attempts"] else "0／0"
        compute=(f"{r['teacher_seconds']:.3f}／{r['teacher_seconds']+r['native_publish_seconds']:.3f}" if r["teacher_attempts"] else
                 f"{r['editor_inference_s']:.3f}／{r['editor_total_s']:.3f}" if arm=="a2" else "见下文")
        detail.append(f"| {LABELS[arm]} | {r['generated_tokens']} | {r['main_forward_batches']} | {r['prefix_refill_calls']} | "
                      f"{forward} | {cache} | {compute} | {r['b3_worker_s']:.3f} |")
    detail+=["","原模型动作含 EOS 并含资源限制下记录的真实动作。教师栏另列实际选词与增量调用。复用率以教师边位点的 BOS 与前缀词元计，计算时扣除即将重送的最后一个输入词元。该比例不等于整条解码成本下降比例。编辑预测栏对于教师包含按两路候选拿现有 KV、贪心前向和形成完整待检图，合计另计完整原生和发布阶段。A1 交叉保留原生成收据中的 KV 预填、复制和耗时。B3 服务秒在工作进程间重叠，不能与其他阶段直接相加推算冷机秒数。","",
             "| 比较 | 新增三维类 | 新增来自编辑槽 | 丢失类 | 未决 | 交付效应 | 组成聚类 95% 区间 | 吞吐效应 |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for code,x in evidence["cross"].items():
        y,z=code.split("-")
        l,h=evidence["intervals"][code]["relative_pct"]
        detail.append(f"| {y.upper()} 对 {z.upper()} | {x['new']} | {x['new_from_edited_slots']} | {x['lost']} | {x['unknown']} | "
                      f"{pct(arms[y]['unique'],arms[z]['unique'])} | [{l:+.2f}%, {h:+.2f}%] | "
                      f"{pct(arms[y]['throughput'],arms[z]['throughput'])} |")
    detail+=["","跨臂类用冻结 P65/E3 双向匹配，以同组成同 seed 已评分的合理结构为范围。未决结构不计入新颖性。聚类 bootstrap 按组成联合重采样，同组成的两套 seed 保持配对，共 20,000 次。",
             "",
             "| 组 | seed | A0 份／分钟 | A1 份／分钟 | A2 份／分钟 | A3 份／分钟 | A4 份／分钟 |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for group,seed in sorted({(r["group"],r["seed"]) for r in evidence["runs"]}):
        by={r["arm"]:r for r in evidence["runs"] if (r["group"],r["seed"])==(group,seed)}
        detail.append("| "+" | ".join((group,str(seed),*(f"{by[key]['unique']} 份／{by[key]['rate']:.2f}" for key in LABELS)))+" |")
    detail+=["",f"A4 在 48 个池内触发 {b['reserved']} 次有限保留，A3/A4 分别有 {a['edited_slots']}/{b['edited_slots']} 条编辑入 B3。"
             f"同池下 A4 合理唯一总数由 {a['unique']} 到 {b['unique']}。名单、队列和被顶替槽原样保存。",
             "","[逐组成数据](W42E_Per_Composition.csv) · [冻结 E3 配对原收据](../raw/frozen-e3-cross-arm.json) · [原始汇总](../raw/development-evaluation.json)"]
    report("W42E_End_to_End_Evaluation",detail)

    verdict=evidence["verdict"]
    final=[
        "# W42 最终 GO / STOP 决策","",
        f"**{verdict}。** A3 交付 {a['unique']} 份合理唯一 CIF，相对 A0 {base['unique']} 为 {pct(a['unique'],base['unique'])}，"
        f"相对 W40 A1 {pct(a['unique'],arms['a1']['unique'])}，相对 W41 A2 {pct(a['unique'],arms['a2']['unique'])}。"
        f"A4 交付 {b['unique']} 份，相对 A3 {pct(b['unique'],a['unique'])}，吞吐从 {a['throughput']:.2f} 到 {b['throughput']:.2f} CIF/min。",
        "",
        "| 开发门槛 | A3 实测 | A4 实测 |",
        "|---|---|---|"]
    labels=dict(delivery=f"相对 A0 交付至少 +5%（至少 {evidence['minimum_deliveries']}）",
                throughput=f"至少为 A0 的 95%（至少 {evidence['min_throughput']:.2f} CIF/min）",
                reasonable=f"合理 CIF 非劣化（A0 {base['reasonable']}）",paired_seed_noninferiority="两套 seed 合理 CIF 均非劣化",
                attributes=f"形成能与带隙命中率非劣化（A0 {base['eform']:.2%}／{base['gap']:.2%}）",
                joint_unique=f"联合属性唯一 CIF 非劣化（A0 {base['joint_unique']}）")
    def display(arm,k):
        r=arms[arm]
        passed=evidence["gates"][arm]["gates"][k]
        values=dict(delivery=str(r["unique"]),throughput=f"{r['throughput']:.2f}",reasonable=str(r["reasonable"]),
                    paired_seed_noninferiority="，".join(f"{x['a0']['reasonable']}→{x[arm]['reasonable']}" for x in evidence["seeds"].values()),
                    attributes=f"{r['eform']:.2%}／{r['gap']:.2%}",joint_unique=str(r["joint_unique"]))
        return f"{values[k]}（{'通过' if passed else '未通过'}）"
    for k,n in labels.items():
        final.append(f"| {n} | {display('a3',k)} | {display('a4',k)} |")
    ci=evidence["intervals"]["a4-a3"]["relative_pct"]
    final+=["",("同池保留增加了编辑占用却降低合理唯一交付，关闭一槽保留方向。"
                if evidence["reservation_hurt"] and b["edited_slots"]>a["edited_slots"] else
                f"同池干预使编辑进入 B3 从 {a['edited_slots']} 增至 {b['edited_slots']}，"
                f"交付净变化 {b['unique']-a['unique']:+d} 份，相对效应 95% 区间 [{ci[0]:+.2f}%, {ci[1]:+.2f}%]。"
                "这项证据保留为路由干预的开发结果。"),
            "",("结束当前局部周期图编辑路线。未证明教师编辑的独立交付与质量收益，后续蒸馏与架构扩展不放行。"
                if verdict=="STOP" else "开发证据支持一次独立确认。任何蒸馏或架构改进，须先以新组成复验并确认真实收益受编辑成本或容量限制。本轮无训练。"),
            "", "正式吞吐要求继续保持为六个独立组分别严格超过固定共享快版 10%。正式组六个未使用。C2、B3、E3、D4、MatterGPT 和 W41 checkpoint、R2 已复核。W40/W41 判定和 R3 状态保持原约定。",
            "","[端到端报告](W42E_End_to_End_Evaluation.md) · [复现命令](W42_Reproduction_Commands.md)"]
    report("W42_GO_STOP_Decision",final)
    print(verdict)


if __name__=="__main__":
    render()
