"""Final reports, matched comparisons, and staged adjudication."""
import csv
from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import numpy as np
from data189 import ROOT,OLD,D,P185,write_csv,sha,dump

P=ROOT/"P189_independent_validation"
H=ROOT/"P186_structured_corruption"

def records(f):
    return list(csv.DictReader(f.open()))

def md(path,text):
    (ROOT/path).write_text(text.strip()+"\n")

def effect(r,scale=100,unit="pp",precision=2):
    n=lambda k: float(r[k])*scale
    return (f"{n('effect'):+.{precision}f} {unit}，95% CI "
            f"[{n('ci95_low'):+.{precision}f}, {n('ci95_high'):+.{precision}f}] {unit}")

def ratio(num):
    return f"{int(num)}/512（{int(num)/512:.1%}）"

def composition_arms():
    src=ROOT/"P189_Composition_Conditioned_Results.csv"
    t=records(src)
    write_csv(H/"P186_Free_Generation_Results.csv",t)
    return {r["arm"]:r for r in t}

def topo_summary():
    out=[]
    all_co=[]
    all_g=[]
    all_k=[]
    groups=defaultdict(list)
    with (P/"P189_Graph_Structures.jsonl").open() as f:
        for line in f:
            r=json.loads(line)
            if r["status"] in ("REFERENCE","ACCEPTED"):
                groups[r["arm"],"accepted_or_reference"].append(r)
            if r["status"] in ("REFERENCE","NATIVE_OR_C2_REJECTED","ACCEPTED","EMPTY_GRAPH"):
                groups[r["arm"],"full_event_completion_before_readout"].append(r)
    for (arm,view),items in sorted(groups.items()):
        co=Counter()
        gain=Counter()
        k=Counter()
        for r in items:
            for q,v in r["labels"]:
                gain[tuple(q)]+=v
            for q,v in r["cooc"]:
                co[tuple(map(tuple,q))]+=v
            k.update({int(j):v for j,v in r["card_values"].items()})
        if not items:
            continue
        total=sum(k.values())
        bn=lambda k:float(np.mean([r[k] for r in items]))
        record=dict(arm=arm,scope=view,groups=len(items),total_pairs=total,pair_multiedge_rate=sum(k0 for k1,k0 in k.items() if k1>=2)/total,
             any_multi_rate=bn("has_multiedge"),mean_edges=bn("edges"),self_image=bn("self_image"),mean_degree=bn("degree_mean"),
             rank_0=sum(r["rank"]==0 for r in items),rank_1=sum(r["rank"]==1 for r in items),
             rank_2=sum(r["rank"]==2 for r in items),rank_3=sum(r["rank"]==3 for r in items),mean_components=bn("components"),
             multiedge_count_MAE_to_same_composition_reference=bn("pair_cardinality_MAE") if arm!="REFERENCE" else None)
        out.append(record)
        all_co.extend(dict(arm=arm,scope=view,left=a,right=b,cooc=c,count_pairs=total,fraction=c/total) for (a,b),c in sorted(co.items()))
        all_g.extend(dict(arm=arm,scope=view,label=g,count=c,fraction=c/sum(gain.values())) for g,c in sorted(gain.items()))
        all_k.extend(dict(arm=arm,scope=view,cardinality=g,count=c,fraction=c/total) for g,c in sorted(k.items()))
    write_csv(P/"P189_Structure_Topology_Summary.csv",out)
    write_csv(P/"P189_Cardinality_Distribution.csv",all_k)
    write_csv(P/"P189_Periodic_Label_Distribution.csv",all_g)
    write_csv(P/"P189_Periodic_Cooccurrence.csv",all_co)
    return [r for r in out if r["scope"]=="accepted_or_reference"]

def run():
    composition=composition_arms()
    q={(a["candidate"],a["reference"],a["metric"]):a for a in records(P/"P189_Paired_Effects.csv")}
    sched=json.loads((D/"schedule_lock.json").read_text())
    ledger=records(D/"GPU_Ledger.csv")
    GPU=sum(float(r["GPU_hours"]) for r in ledger)
    tf=topo_summary()
    train=records(ROOT/"P189_Training_Learning_Curves.csv")
    den=records(H/"P186_Denoising_Results.csv")
    ends={r["arm"]:r for r in train if r["stage"]=="train" and r["step"]=="24000"}
    dmatch={(r["arm"],r["corruption"]):r for r in den if r["step"]=="24000"}
    raw_baselines=("C1","C2_random","M0")
    r3={ref:q["C3_periodic",ref,"unique"] for ref in raw_baselines}
    gate=all(float(r["effect"])>=.03 and float(r["joint95_low"])>0 for r in r3.values())
    guard=all(float(q["C3_periodic",a,k]["joint95_low"])>=lim for a in raw_baselines for k,lim in
                (("valid",-.02),("unique",-.02),("geometry",-.05)) if q["C3_periodic",a,k].get("status")=="MEASURED") and all(q["C3_periodic",a,"geometry"].get("status")=="MEASURED" for a in raw_baselines)
    if gate and guard:
        raise RuntimeError("P188 should be run before sending the final report")
    if any(float(x["joint95_high"])<.03 for x in r3.values()) or any(
        float(q["C3_periodic",ref,"valid"]["joint95_high"])<-.02 for ref in raw_baselines):
        status="STOP"
    else:
        status="INCONCLUSIVE"
    c3i=q["C3_periodic","C1","unique"]
    c3r=q["C3_periodic","C2_random","unique"]
    c3m=q["C3_periodic","M0","unique"]
    c3v=q["C3_periodic","M0","valid"]
    c3t=q["C3_periodic","M0","unique_throughput_relative"]
    small=json.loads((P185/"conditional_stats_solver_check.json").read_text())
    ds=json.loads((P185/"matched_mask_nll.json").read_text())
    topo_cols=["| 臂 | 候选图 | 每对平均多重边率 | 边数均值 | 自镜像/图 | 秩 3 | 对照数量 MAE |",
               "|---|---:|---:|---:|---:|---:|---:|"]
    for a in tf:
        mae=a["multiedge_count_MAE_to_same_composition_reference"]
        topo_cols.append(f"| {a['arm']} | {a['groups']} | {a['pair_multiedge_rate']:.2%} | {a['mean_edges']:.2f} | {a['self_image']:.2f} | {a['rank_3']} | {f'{mae:.3f}' if mae is not None else '—'} |")
    md("P189_Structural_Distribution_Analysis.md",f"""
# 周期图诊断及结构多样性

以下只展示通过原生与 C2 的图及 64 个相同组成参考。完整图在读出前的分布另列，防止忽视失败的构成。

{chr(10).join(topo_cols)}

候选端点对的基线区间包含空组。数量 MAE 为候选与同一有序元素列表参考图的逐对数量差的平均值，作描述性距离，不把参考当作自由生成唯一真值。每种多重边数量、27 标签和组内共现的完整分布各有 CSV。E2 按固定 P10 判等，E3 按冻结的双向 StructureMatcher。新颖性报告相对给定组成的独立参考图，训练按组成分离，本任务不以训练集匹配率作非平凡新颖性证据。最终合理 CIF 逐条核对化学组成。几何距离使用冻结指纹，只用至少两个可用端点的组成组并报告配对数。所有失败仍计入主指标分母。

[数量分布](P189_independent_validation/P189_Cardinality_Distribution.csv) · [共现](P189_independent_validation/P189_Periodic_Cooccurrence.csv) · [成对区间](P189_independent_validation/P189_Paired_Effects.csv)。
""")
    m=[
        dict(arm="M0_B1_slots",noise="ordinary slot IID",predictor="ordered event factorization",status="MEASURED",note="P184 B1 6000-state continuation"),
        dict(arm="C1",noise="channel IID",predictor="independent BCE",status="MEASURED",note="representation bridge and comparable control"),
        dict(arm="C2_random",noise="fixed random groups of 27",predictor="independent BCE",status="MEASURED",note="same group size control"),
        dict(arm="C3_periodic",noise="same endpoints groups of 27",predictor="independent BCE",status="MEASURED",note="periodic grouping, no set-effect tested")]
    for arm in ("M3","M4","H1","H2","H3","H4","H5","C4_neighbor","noise_head_interaction"):
        m.append(dict(arm=arm,noise="",predictor="",status="NOT_RUN",note="preregistered mechanism gate did not release; CPU set tests separately"))
    write_csv(ROOT/"P189_Noise_Head_Factorial_Results.csv",m)
    write_csv(ROOT/"P189_MatterGPT_C2_Fair_Comparison.csv",[dict(arm=x,status="NOT_RUN",reason="P188 dependent mechanism gates not passed") for x in ("G0","G1","G2","G3")])
    write_csv(ROOT/"P189_Property_Conditioned_Results.csv",[dict(arm=f"A{i}",status="NOT_RUN",reason="P188 dependent mechanism gate not passed") for i in range(6)])
    comp_table=["| 解码/去噪臂 | 原生与 C2 | 合理 CIF | 合理且唯一 CIF | 步数 |",
                "|---|---:|---:|---:|---:|"]
    for a,x in composition.items():
        comp_table.append(f"| {a} | {ratio(x['graph_accepted'])} | {ratio(x['reasonable_CIF'])} | {ratio(x['unique'])} | {sched[a]['steps']} |")
    table="\n".join(comp_table)
    power=next(r for r in records(P/"P189_Planning_Power.csv") if r["n"]=="64" and r["delta"]=="0.03" and r["alpha_rule"]=="unadjusted")
    facts=[
      ("B1 正向独立遮蔽排序的整个事件槽，反向分槽预测、分字段采样、同图重复拒绝。","P185 B1 代码审计"),
      (f"控制组内探测不支持组成平均的预测改善，收敛复核为 {small['cluster_mean_nll_gain']:+.6f} nat。","P185 持出检验"),
      (f"整组遮蔽 NLL 多 {ds['effect_nats']:.4f} nat/边；B1 精确恢复率相同。可以说明预测难度，真实改进空间未获确认。","P185 配对遮蔽"),
      ("42 个 C2 与原生拒绝均有覆盖缺失，5 个事件槽提议耗尽，10 个重建或几何失败。","57 单请求"),
      (effect(c3i),"C3 vs iid C1 合理唯一 CIF"),
      (effect(c3r),"C3 vs 等规模随机组 合理唯一 CIF"),
      ("未放行数量辅助预测权重，独立价值未验证。","H1 NOT_RUN"),
      ("归一化集合概率数学通过，真实预测没有比较。","Gate 2 NOT_RUN"),
      ("动态规划通过 23 个配置的枚举与梯度检查。","概率测试"),
      ("805,000 次 CPU 抽样，合法数量和子集频率通过。","抽样明细"),
      ("Top-k vs 学习集合权重未运行。","H2/H3 NOT_RUN"),
      ("没有组合训练，交互作用不估计。","M3/M4 NOT_RUN"),
      (effect(q["C3_periodic","B1_historical","unique"]),"同一新组成队列历史检查点描述臂"),
      (effect(c3m),"继续训练 24,000 步的 M0"),
      (effect(c3v)+"；多样性需看指纹区间和有效目标数。","成对护栏"),
      ("报告完整周期分布、多重边共现、度、秩及去重；变化不能自动解释为贴近真实分布。","结构分布 CSV"),
      ("P188 没有获放行。","MatterGPT 公平对照 NOT_RUN"),
      ("未执行双属性扩散，没有性质前向。","属性 NOT_RUN"),
      ("未进行联合属性代理评估。","属性 NOT_RUN"),
      ("仅组成任务的模型计算时长和重放等预算表均提供；无属性合格 CIF 定义。","效率表及配对表"),
      ("集合 DP 在真实 GPU 冻结训练和生成臂没有执行，成本未测。","CPU 正确性记录"),
      ("只有 P186 已测，结合随机组和普通对照判独立收益。","模型消融表"),
      ("标准集合概率已有先例；缺少 PMD 独立实效和正式原创资格。","文献查新"),
      (f"{status}。第一创新点照旧。","最终裁决"),
      ("本轮三 Seed 不应自动启动。","独立实效门未通过")]
    md("P189_Claim_Evidence_Matrix.md","# 25 项结论\n\n| 问题 | 结论 | 证据 |\n|---:|---|---|\n"+
        "\n".join(f"| {i} | {a} | {b} |" for i,(a,b) in enumerate(facts,1)))
    reason=("至少一项公平对照的主要指标同时区间上界低于预声明 +3pp，或合理结构护栏明确失败"
            if status=="STOP" else "观察区间未同时满足 +3pp 与护栏，现有固定训练 Seed 的证据不足以确认实际增益")
    md("P189_GO_STOP_Decision.md",f"""
# {status}

{reason}。裁决限定本轮一次继续训练的网络、数据及推理预算。

{table}

- 周期组 vs iid 同架构的合理唯一 CIF 差 {effect(c3i)}。
- 周期组 vs 同规模随机组的合理唯一 CIF 差 {effect(c3r)}。
- 周期组 vs 原 B1 同预算续训的合理唯一 CIF 差 {effect(c3m)}，合理 CIF 差 {effect(c3v)}。
- 等时间相关证据是重放而来的阶段式吞吐。周期组 vs M0 估计差 {effect(c3t,100,"%",1)}，实测逐阶段和端点配额各有明细。

Gate 0 在已实现定义域内通过。Gate 1 未放行，Gate 2 只有数学测试通过且模型部分 NOT_RUN。Gate 3 未通过。Gate 4、P188、公平 C2和双属性、AR-Diff、Confirmation 均 NOT_RUN。没有更改 C2 或 P96，也没有解封 P146 Final。

P186 四个训练臂各 24,000 次同批大小更新，学习曲线来自实际 GPU。64 新组成以配对统计为单位，训练 Seed 仅一个。按 P184 配对 SD={float(power['historical_SD']):.3f} 规划，64 个组成检出 +3pp 的双侧 5% 功效约 {float(power['power']):.1%}，达到 80% 约需 {power['needed_80']} 个组成。区间很宽的小效应保持不确定。冻结模型属性信号和三维重建质量分别报告，没有真实物理属性推断。
""")
    md("P189_Independent_Mechanism_Ablation.md",f"""
# 分组语义、表示与集合头

1. 语义分组：C3 vs C2_random 相同分组大小、简单 Bernoulli 头、参数和训练曝光，差 {effect(c3r)}。
2. 分组时钟：C3 vs C1 仅改变遮蔽及逆揭示单元，差 {effect(c3i)}。
3. 原事件槽对照：C3 vs M0 差 {effect(c3m)}。事件槽与候选通道架构本身不同，主干迁移一致，训练参数略有区别，因而不将差值全部归因于语义分组。
4. 24,000 步共同周期遮蔽的非空多重边组精确率，C1 {float(dmatch['C1','periodic']['multiple_exact']):.2%}、C2_random {float(dmatch['C2_random','periodic']['multiple_exact']):.2%}、C3 {float(dmatch['C3_periodic','periodic']['multiple_exact']):.2%}。结构级科学结论来自真正 CIF 读出，去噪表列 Recall/Precision/F1。
5. 集合头、独立辅助头、精确采样与 Top-k 的权重对照 NOT_RUN，因子交互不可识别。CPU 数学验证与无真实生成的机制结论均独立保留。
""")
    md("P186_structured_corruption/P186_GO_STOP_Decision.md",f"""
# {status} — P186 周期分组未获独立放行

24,000 次更新全部完成，候选数和实际 P96 结构载入到位。C3 vs C1 {effect(c3i)}，C3 vs 随机分组 {effect(c3r)}，主终点为合理唯一 CIF。局部邻域 C4 NOT_RUN。
""")
    md("P187_cardinality_conditioned_set_denoising/P187_GO_STOP_Decision.md","""
# CPU PASS，模型 NOT_RUN

DP、精确采样和张量回归通过。P185 受控关系门不足，集合权重、辅损失和 Top-k 生成未训练或评估。
""")
    md("P188_property_conditioned_generation/P188_GO_STOP_Decision.md","""
# NOT_RUN

依赖 P186 或 P187 的独立生成收益。没有生成公平的组成输入 MatterGPT、属性标签模型、D4 输出、DFT 或替代属性评价。
""")
    rc=json.loads((P/"p96_shared_recovery"/"receipt.json").read_text())
    micro={r["operation"]:float(r["median_ms"]) for r in records(ROOT/"P187_cardinality_conditioned_set_denoising/P187_CPU_Head_Microbenchmark.csv") if r["groups"]=="256"}
    md("P189_Compute_Cost_Summary.md",f"""
# 计算成本

实际 GPU 用量 {GPU:.5f} GPU·h，含训练、Validation 和 Discovery，卡 UUID 和实际计费见 [台账](data/GPU_Ledger.csv)。P186 四臂均完成 24,000×32=768,000 次正式曝光，工程小批另计。每臂最后 12,000–24,000 步学习曲线保留。M0 参数 {ends['M0']['params']}，二值通道臂均 {ends['C1']['params']}。统一 8 候选批的共同 Transformer 主矩阵乘估算，约 0.864 GFLOPs（149 tokens 的 M0）和 1.504 GFLOPs（230 tokens 的通道臂），未涵盖全部头与同步成本。相同更新数代表曝光相同，不能单独代表等 FLOPs。

P96 活跃 CPU 共 {rc['total_wall_s']:.2f} 秒，含 {rc['prewarm_wall_s']:.2f} 秒线程池预热，逐任务 90 秒，固定最多 {rc['workers']} workers。完全相同 SLICES 与重建 RNG 的请求才用同证据复用。成本表同时提供独立 forward 次数、模型段墙钟、C2、原生检查、P96 实测墙钟、作业和公平收费的 16 工人排程复算。等两类预算基于组成前缀截断，真实端到端性能另需交错直测。本轮新增 SET 训练/推理的 GPU 成本未测。孤立 CPU 微基准的 256 组、27 通道、单线程结果为，BCE 反传 {micro["BCE_backward"]:.3f} ms，集合负对数反传 {micro["SET_backward"]:.3f} ms，独立 Bernoulli 抽样 {micro["Bernoulli_sample"]:.3f} ms，精确集合抽样 {micro["SET_exact_sample"]:.3f} ms。该单算子比率不代表端到端模型。

计划功效使用 P184 同组成配对方差作外推。当前最终判断依赖真实 Discovery 区间，而非计划功效推断。
""")
    md("P189_README.md",f"""
# P185–P189 Periodic Multi-edge Diffusion

**{status}，当前 PMD 不放行为第二创新点。** {reason}。P185 原始 B1 57 失败可追溯。分组对照完成四个臂各 24,000 次更新及 64×8 个新组成请求。集合概率 CPU 验证通过，复杂联合预测依照原任务门槛未获训练放行。

{table}

主要效应 C3 vs iid {effect(c3i)}；vs 同大小随机分组 {effect(c3r)}；vs B1 续训 {effect(c3m)}。总计 {GPU:.5f} GPU·h。使用一个继续训练 Seed，历史最优 B1 同新组成回放仅作描述行。旧 Final 仍封存。

[完整裁决](P189_GO_STOP_Decision.md) · [25 项回答](P189_Claim_Evidence_Matrix.md) · [失败归因](P189_B1_Failure_Analysis.md) · [组内依赖](P189_MultiEdge_Dependency_Report.md) · [等预算及功效](P189_Compute_Cost_Summary.md) · [所有成对区间](P189_independent_validation/P189_Paired_Effects.csv) · [逐请求](P189_CIF_Reconstruction_Results.csv) · [SHA256SUMS](SHA256SUMS)。
""")
    dump(D/"decision.json",dict(status=status,gate0="PASS_IN_DEFINED_DOMAIN",gate1="NO_RELEASE",gate2="CPU_PASS_GPU_NOT_RUN",
      gate3="NO_RELEASE",gate4="NOT_RUN",burn=GPU,cohort=64,requested=2560))
if __name__=="__main__":
    run()
