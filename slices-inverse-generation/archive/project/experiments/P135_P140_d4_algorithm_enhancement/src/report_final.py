"""Render results and archive by decision without changing any historical artifact."""
from collections import Counter, defaultdict
from pathlib import Path
import ast
import csv
import gzip
import platform
import re
import socket

import numpy as np

from shared import A, DATA, ROOT, arm, csv_read, csv_write, dump, read, sha
from report_static import save, pp, dist, stat_table

WORK=DATA/"model_pilot"
PROOF={"valid":"合理结构","eform_hit":"形成能代理","gap_hit":"带隙参考","joint":"联合代理"}
NAME={401:"自适应质量全局选集",402:"覆盖与离群风险选集",403:"不确定性鲁棒选集",404:"弛豫一致性度量",
      405:"拓扑—几何—属性距离",406:"Set Transformer",407:"周期结构事件解码",408:"同组成反事实条件训练",
      409:"集合感知偏好优化",410:"集合边际信用"}
SOURCES={401:"static.py",402:"static.py",403:"audit_campaign.py + verify_sources.py",404:"audit_campaign.py + verify_sources.py",
         405:"views.py",406:"ceiling.py",407:"event_gate.py + generation.py + pilot_evaluation.py",
         408:"audit_campaign.py + condition_probe.py",409:"credit.py + adapters.py + adapter_controls.py + pilot_evaluation.py",
         410:"credit.py + credit_diagnostics.py + adapters.py + adapter_controls.py + pilot_evaluation.py"}
HISTORY={401:([111,116,118],"P111 的高回退率以迁移队列为边界。P118 已有阈值和机制消融。D401 增加池内 MAD 预算"),
         402:([31,34,111,116],"旧 DPP、MAP-Elites 和 MaxMin 已有覆盖/距离比较。D402 只验证覆盖、离群和分离量组合"),
         403:([95,117,119],"旧物理审计保留独立校准不足。收敛风险模型需要同势全 K8 标签"),
         404:([95,96,117,119],"旧重构回放和弛豫归档的目标、势和覆盖不同。新目标为异源弛豫后的结构等价"),
         405:([71,104,111],"旧 E3、等价序列与几何观察提供标签。新方向用周期不变量构成多视图，按同一可行域验收"),
         406:([111,115,116,118],"旧 D4 与普通候选选择已证实强基线。新方向拆分同池相互作用与评分参数量"),
         407:([28,69,70,72,111],"旧 CADD 只有小样本收益信号，拓扑距离对重复预测较弱。新方向使用完成周期边的边际变化和前置盲测"),
         408:([17,21,22,40,42,76,82],"旧条件融合、课程和同组成诊断已经指出条件信号弱。新方向要求真正同计算协议的交叉匹配"),
         409:([31,69,111,112],"旧 DPO 缺少预定的配对数量，旧解码多样性发现需独立端点。新方向实测同对随已有集合变动而翻转"),
         410:([31,34,111,117],"旧 MAP-Elites/GRPO 未通过门。本轮显式重算删除候选后的最优集合，并通过离线门再做等预算后训练")}
DESIGN={
401:"令 q_i 为 P0 绝对误差。仅在合法及误差均值可行的三元组中最大化 min d_ij。预算 δ(X)=min(0.025,0.5 MAD(q_i))，尾端误差对 D2 最多放宽 0.05 eV/atom。",
402:"枚举原 D4 质量域，用 0.50×平均分离、0.30×代表覆盖、0.20×最小分离与 −0.15×最近邻离群项选择。",
403:"候选的风险项可进入约束优化，但先验证 `P(弛豫收敛 | P0 误差, log1p 初始力)`。只有风险校准覆盖所有候选，才比较 D4 和风险规避域。",
404:"在同组成两个 CIF 都弛豫收敛时，把终态 E3 同一性作为标签，拟议将弛豫前几何/拓扑距离映射到终态距离。终态信息仅作为标签。",
405:"将 d_geom、d_top、两者乘积与 P0 误差间隔输入带 L2 的 logistic。只改变 D4 多样性距离；固定几何和固定融合是对照。",
406:"对原始池的 8 个候选等宽嵌入，分别对候选按点编码、全集均值或注意力编解码；对三元组作不变评分。训练前用 E3 真值穷举建立唯一率上限。",
407:"只在合法周期镜像动作处，根据提交后新增的规范不变量与已结束候选的最大重叠减 logits。所有合法支持沿用 C2，屏蔽规则原封复用。",
408:"拟议 L=L_MLE+λ softplus(−Δ)，Δ 为同组成、同晶系的正确条件与交叉错误条件两对归一化 log p 的差。标签未认证即不训练。",
409:"质量筛选后的 E3 互补性决定给定已有集合的胜负，用固定 reference 的 DPO logistic 训练残差。显式版本额外同步输入 16 维 motif 向量，隐式版本不输入上下文。",
410:"固定 R=3，以同池质量、距离及合格性精确枚举 V(X)，逐槽计算 V(X)−V(X\\i)，并计算精确 Shapley。RFT 只在历史 C2 teacher 行为上加权 NLL。"}
SOURCE_PHASE={401:"P135_D401_Results.md",402:"P135_D402_Results.md",403:"P136_Risk_Calibration.md",404:"P136_Relaxation_Metric_Results.md",
              405:"P135_D405_Results.md",406:"P137_Set_Selection_Results.md",407:"P138_D4_Integration_Results.md",
              408:"P138_Counterfactual_Training.md",409:"P139_Preference_Training_Results.md",410:"P139_RL_Training_Results.md"}
ARMFILES={407:("C2","Temperature","Nucleus","Token","Event","DBS"),
          409:("QualityDPO","DiversityDPO","ShuffledContextDPO","SetWeightedDPO","SetDPO"),
          410:("OfflineMLE","IndividualRFT","DiversityRFT","SharedRFT","MarginalRFT")}


def local(p,name,body):
    (p/name).write_text(body.strip()+"\n")


def percent(x):
    return f"{float(x)*100:.2f}%" if x is not None and x!="" else "—"


def dec(x):
    return f"{float(x):.5f}" if x is not None and x!="" else "—"


def pool_rows(summary, stages, names):
    q=["| 阶段 | 方法 | 合理率 | 严格/原生图率 | 形成能命中 | 带隙参考命中 | 联合命中 | E3 唯一率 | 平均距离 | 回退 |",
       "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for s in stages:
        for a in names:
            r=summary[s,a]
            q.append(f"| {s} | {a} | {percent(r['valid'])} | {percent(r['native'])} | {percent(r['eform_hit'])} | "
                     f"{percent(r['gap_hit'])} | {percent(r['joint'])} | {percent(r['unique_ratio'])} | "
                     f"{dec(r['geometry'])} | {percent(r['fallback_rate'])} |")
    return "\n".join(q)


def pair_row(c):
    g=c["metrics"]
    quality=" / ".join(f"{100*g[k]['lower_simultaneous']:+.2f}" for k in PROOF)
    est=g["unique_ratio"]
    ci=c["family_ci"]
    return (f"| {c['left']} − {c['right']} | {pp(est)} | [{100*ci[0]:+.2f}, {100*ci[1]:+.2f}] | "
            f"{pp(g['joint'])} | {dist(g['geometry'])} | {quality} | {est['win']}/{est['tie']}/{est['loss']} | "
            f"{'PASS' if c['worthwhile'] else 'FAIL'} / {'PASS' if c['quality_ni'] else 'FAIL'} |")


def comparison_table(comparisons):
    return "\n".join(["| 对照 | E3 唯一率差 pp，95% CI | 主指标族校正 CI | 联合命中 pp | 指纹均距 | 四护栏同步下界 pp | 赢/平/输 | 实际幅度 / 质量门 |",
        "| --- | ---: | ---: | ---: | ---: | --- | ---: | --- |",*[pair_row(c) for c in comparisons]])


def controls(result, stages):
    return "\n\n".join(f"### {s}\n\n{comparison_table(result['comparisons'][s])}" for s in stages)


def summary_text(directions, final_status):
    defs={
        401:"比固定质量限额 B06 的唯一率更低，也未超过 D4。",
        402:"平均指纹距离增加，唯一率与 D4 持平。",
        403:"选后 40 个结构中出现风险线索，部署校准缺少全池数据。",
        404:"共同收敛只有 6 对，终态度量训练停止。",
        405:"学习型距离的 E3 区分低于冻结几何距离，最终集合也未超越 D4。",
        406:"完全揭示全池 E3 后仍只有 +0.61pp 唯一率余量，训练前停止。",
        407:"16 臂统一评价中，事件臂只改变 12/96 条 Token 序列。未筛唯一有效率与原生 C2 同为 79/96，D4 输出均为 36/36。",
        408:"形成能条件影响局部 logits，可信反事实同协议组为零；当前主模型不接收带隙字段。",
        409:"对普通质量 DPO 的未筛点估计 +7.29pp，跨臂校正下界到零。打乱上下文臂同为 80/96，D4 后与 C2 均 36/36。",
        410:"LOO 信息强，但未筛唯一率相对共享奖励 −1.04pp，D4 后和原生 C2 均 36/36。在线 RL 受系统门约束。"}
    return defs


def gen_only(d,n):
    return d[n]["comparisons"]["D4"][-1] if n in (409,410) else d[n]["comparisons"]["D4"][0]


def forward_counts(arm_name, receipt):
    rows=read(WORK/"Frozen_requests.json")
    batches=defaultdict(list)
    for row in rows:
        key=row["target_id"] if arm_name=="DBS" else row["draw_index"]
        batches[key].append(len(row["prompt"]))
    assert max(map(len,batches.values()))<=20
    assert sum(sum(x) for x in batches.values())==receipt["counts"]["prefill_prompt_tokens"]
    # Width is 20 and every scheduled request enters an empty scheduler for its batch.
    # Each fresh batch calls SlotKV.prefill once and PromptCache.decode max_len times.
    prefill=sum(1+max(x) for x in batches.values())
    return prefill, receipt["counts"]["forwards_including_batch_steps"]+prefill


def table_cost(summary, receipts):
    head=["| 臂 | 生成墙钟 s | 生成 Token / 物理行 | 后缀／含提示总批前向 | 提示 Token 行 | motif 试算 | 合理唯一 / 96 | 每池 D4 唯一合计 / 36 |",
          "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for a,z in receipts.items():
        t=z["counts"]
        unused,total=forward_counts(a,z)
        head.append(f"| {a} | {z['wall_s']:.2f} | {z['tokens']}/{t['rows']} | {t['forwards_including_batch_steps']}/{total} | "
                    f"{t['prefill_prompt_tokens']} | {t['event_candidate_evaluations']} | {summary['RAW',a]['unique_count']} | {summary['D4',a]['unique_count']} |")
    return "\n".join(head)


def later_reports(d, summary, receipt, geo, pr, st):
    nonlist=read(arm(409)/"signal_diagnostic.json")["observed"]
    signal=read(arm(410)/"signal_diagnostic.json")["observed"]
    draft="一个训练 Seed 9301。12 个历史 Discovery 条件 × 八个共享推理 tape，96 个请求/臂。D2/D4 分开，失败保留。组成/目标簇 20,000 次配对 bootstrap，主唯一率双侧 CI，跨比较 Bonferroni，四项护栏单侧 Bonferroni。结果缺少跨训练 Seed 和新的 Final 目标确认。"
    q="形成能和带隙是冻结 ALIGNN 代理/参考，合格筛选用冻结 NequIP-L P0，结构去重用独立的双向 StructureMatcher。几何采用历史 NequIP-S 重构链。独立物理重复只来自 P117，当前 Pilot 不提供新的 DFT 或 MatterSim 交叉势证据。"
    baseline=ARMFILES[407]
    save("P138_Candidate_Pool_Results.md",f"""
# P138 原始候选池

{draft}

每臂使用不同策略但相同 checkpoint、条件、提示、最大长度、RNG 及重构 RNG。DBS 走确定性 argmax。以下率的分母是八个请求，完整指标见 [全臂表](data/model_pilot/arm_metrics.csv)。实际成本以 Token 和批前向为准。事件臂与原生 C2 有 12/96 条完整序列不同，实测执行 118,044 次合法镜像候选 motif 比较，重构后的独立唯一率相同。

{pool_rows(summary,('RAW',),baseline)}

{controls(d[407],('RAW',))}

{q}
""")
    save("P138_D4_Integration_Results.md",f"""
# P138 D2/D4 集合效果

{draft}

{pool_rows(summary,('D2','D4'),baseline)}

{controls(d[407],('D4',))}

{q}
""")
    save("P138_GO_STOP_Decision.md",f"""
# P138 裁决

D407 **{d[407]['status']}**，原始候选池强对照门为 {d[407]['gate1']}，最终系统门为 {d[407]['gate2']}。第 8 个完整周期边对 E3 重复的提前识别有证据，自由生成端点以固定门槛单独裁决。

D408 **STOP**。固定模型响应已测，训练与系统数据未准入。任何 logits 结果均不能改成属性改善结论。
""")
    a=["| 折 | 池 | 有上下文偏好对 | 真正翻转 | 翻转率 | 有信号组成组 | 上下文行 |",
       "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in nonlist:
        a.append(f"| {r['fold']} | {r['tested_pools']} | {r['pairs_with_context_preference']} | {r['reversed_pairs']} | "
                 f"{percent(r['ratio'])} | {r['groups']} | {r['n_context_rows']} |")
    teacher=read(DATA/"teacher_receipt.json")
    save("P139_Preference_Dataset_Audit.md",f"""
# P139 偏好数据

候选与上下文须经有效 CIF、独立联合代理命中、P0 误差≤0.35 和同池指纹检查。以两候选的 E3 新增类数差定义胜负，且 P0 分数接近。真实上下文更换可导致同一对翻转。配对组成分组，禁止 Discovery 进入适配训练。

{chr(10).join(a)}

阈值是训练组≥30、翻转≥5%，通过。{teacher['n']} 条历史序列获得冻结 reference，合法支持完全一致。原生模型未改权重。训练用 128、校准用 40 个条目。边际偏好权重由二元 E3 新增差而来，在纳入的偏好对里绝对差恒为 1，隐式版实测的是偏好标签的边际构造。

见 [偏好全表](D409_set_aware_preference_optimization/candidate_context_preferences.csv)、[训练选样清单](data/preference_train_input_ids.json)、[教师 SHA](data/teacher_legal_logits.pt)。
""")
    ap=signal["ap_against_oracle"]
    save("P139_Marginal_Reward_Analysis.md",f"""
# P139 集合信用机制

优化 `V(X)=max_S [平均合格质量 + .55×距离项 + .12×有效槽奖励]`，候选域保持 P0 质量约束。K=8 精确枚举，Shapley 枚举全部候选子集并验证效率等式。R=3 且缺候选时保留空槽效用，故增加任一候选的 `V` 不降低。

Discovery 共 {signal['pools']} 池、{signal['all_slots']} 槽。LOO 非零为 {percent(signal['nonzero_fraction'])}，至少两条非零贡献的池为 {percent(signal['pools_with_two_or_more'])}。相对同域独立 E3+ALIGNN 集合 oracle 的 AP，独立质量 {ap['independent_quality']:.4f}、LOO {ap['leave_one_out']:.4f}、Shapley {ap['shapley']:.4f}。训练信号与该 oracle 共享域但使用不同目标。LOO 与质量 Spearman 为 {signal['marginal_vs_quality_spearman']:.4f}。强前置线索通过。

按 [有效和重复分层](D410_set_marginal_credit_rl/reward_strata.csv) 检查无效、重复、独特与独立代理错失的信用。距离权重 0.275／0.55／0.825 的 [敏感性](D410_set_marginal_credit_rl/reward_weight_sensitivity.csv) 单列。顺序依赖的候选会影响后续候选，此时删除任意一条样本的基线可能依赖该动作，不能直接套用独立采样下的零期望项推导。
""")
    for n,title,extra,filename in [
        (409,"集合偏好后训练","显式上下文为前序结构的 16 维 motif 摘要；隐式版本不使用它。reference 与训练均在相同 C2 合法 action support，在校准集选档并按原生采样截断配置部署。","P139_Preference_Training_Results.md"),
        (410,"集合信用离线后训练","OfflineMLE、独立质量、按 E3 频次折扣、共享集合与 LOO 使用相同历史训练轨迹、C2 教师 logits、初始化和更新预算。on-policy REINFORCE、GRPO、策略更新与新环境 rollout 训练均 NOT_RUN。","P139_RL_Training_Results.md")]:
        names=ARMFILES[n]+("C2",)
        save(filename,f"""
# P139 {title}

{draft}

{extra} 每臂 600 步，校准只在 100／300／600 选档；完整训练 Token 和选择见方向内权重身份与训练表。所有组只更新轻量 adapter。

{pool_rows(summary,('RAW','D4'),names)}

{controls(d[n],('RAW','D4'))}

{q}
""")
    save("P139_Reward_Hacking_Audit.md",f"""
# P139 训练与评价的奖励投机审计

训练奖励的共同合格域来自 P0，D410 的训练信号使用池内几何代理，没有用目标测试的最终 ALIGNN 准确率作更新。D409 的历史偏好用了独立 E3 与 ALIGNN 门槛，并且终点评价仍用同一评价器家族。Discovery 的目标组成与训练历史严格分隔，指标层面仍可能有同源偏差。

{pool_rows(summary,('RAW','D4'),ARMFILES[409]+ARMFILES[410]+('C2',))}

原始 P0 误差、请求失败、几何规模和命中支持全部分开记录，不能把训练损失下降写成物理性质改进。P0 初筛后的微小误差变化仅是代理链描述。以固定请求而非成功样本作主分母。新增跨势物理验证与 DFT 为零。
""")
    save("P139_GO_STOP_Decision.md",f"""
# P139 裁决

D409 **{d[409]['status']}**，前置上下文翻转通过，真实端点第一门 {d[409]['gate1']}、系统门 {d[409]['gate2']}。
D410 **{d[410]['status']}**，前置信用信号通过，真实端点第一门 {d[410]['gate1']}、系统门 {d[410]['gate2']}。在线强化学习依赖下一道门，实际标记 NOT_RUN。保留阴性、小样本与机制结果分别可追溯。
""")
    cap=read(arm(406)/"result.json")
    b02=next(x for x in st["results"] if x["left"]=="B02")
    save("P140_D4_Oracle_Gap_Analysis.md",f"""
# P140 D4 与精确 Oracle 的差距

同 D4 锚点、可行域及真实回退策略，精确 MaxMin 的最小距离差 {dist(b02['metrics']['min_pairwise'])}，相对基线 {100*b02['metrics']['min_pairwise']['delta']/b02['metrics']['min_pairwise']['right']:.2f}%。E3 唯一类别在存在性上至多取三类；完全无质量约束的增量 {pp(cap['capacity']['metrics']['unique_ratio'])} pp。

{stat_table(st['results'])}

两个 Oracle 分开保存。E3_Oracle 逐池保留四项实际冻结质量；UNCONSTRAINED_E3_UPPER 仅为容量证明。均使用事后标签，不能部署。实际筛选只使用可观察质量和几何。
""")
    with (ROOT/"P135_Quality_Diversity_Pareto.csv").open() as f:par=list(csv.DictReader(f))
    front=sum(x["deployable_pareto"]=="True" for x in par)
    ond=sum(x["D4"]=="True" and x["deployable_pareto"]=="True" for x in par)
    save("P140_Quality_Diversity_Pareto.md",f"""
# P140 质量与多样性曲面

P116 主面板的 {len(par):,} 条组合中，{front:,} 条位于有效数、较低平均 P0 误差及较大最小指纹距离构成的同池 Pareto 前沿。D4 有 {ond}/{st['primary_pools']} 个池落在此前沿。相同池内组合高度相关，判定分母仍为组成目标组。主要对子和置信区间见 [精确对照](P140_D4_Oracle_Gap_Analysis.md)。全曲面见 [CSV](P135_Quality_Diversity_Pareto.csv)。

D402 能提高平均距离，精确 MaxMin 能提高最小距离，两者都未提高 E3 唯一率。质量过滤与终态物理效果仍须按不同证据理解。
""")
    save("P140_Transformer_Architecture_Comparison.md",f"""
# P140 Transformer 集成比较

| 方向 | 架构或行为改变 | 实验证据 | 训练 |
| --- | --- | --- | --- |
| D406 | 跨候选无序注意力 | 三个容量烟测架构置换误差≤3e−8，容量审计结束 | NOT_RUN |
| D407 | 完成周期边处，在当前合法 logits 上依赖历史 motif | 独立于 token 频次的重复识别，单 Seed 96/臂自由生成 | 冻结主干 |
| D408 | 拟议同组成匹配的 Transformer 优化目标 | 6 次冻结前向，0 个严谨同功能协议分组 | NOT_RUN |
| D409 | 可选此前候选的上下文残差 | 五个偏好臂真实适配及端点配对 | CPU 轻量适配 |
| D410 | 质量域内的精确 LOO 加权目标 | 五个 RFT 臂真实适配及端点配对 | CPU 离线适配 |

P113 中的 MLE、K2、PRA、PRA+K2 按原队列保留。没有把历史模型混并成当前 CPU 新生成的多个训练 Seed。见 [历史分层表](data/static_by_cohort_seed.csv)。
""")
    save("P140_Preference_and_RL_Comparison.md",f"""
# P140 偏好与信用分配

D409 的上下文反转率证明个体质量排序遗漏集合状态。显式 SetDPO 与普通质量、几何多样性、打乱上下文、隐式偏好对照等量训练，实际系统门为 {d[409]['gate2']}。D410 的 LOO 对同域 E3/ALIGNN oracle AP 为 {ap['leave_one_out']:.4f}，普通 P0 为 {ap['independent_quality']:.4f}。离线 RFT 实际系统门为 {d[410]['gate2']}。冻结比较和 CI 见 [DPO](P139_Preference_Training_Results.md) 与 [RFT](P139_RL_Training_Results.md)。

若 `X_i∼πθ(.|c)` 条件独立，则对每个 i，给定 `X_−i` 的 `E[∇ log πθ(X_i|c) V(X_−i) | X_−i,c] = 0`。因此去掉该项保留 `∇ E[V(X)]` 的无偏性。需要合法动作支持和实际采样分布匹配。历史 RFT 用的是风险受控的监督 NLL，无法据此标记策略梯度结果。顺序集合条件时独立性不成立。
""")
    save("P140_Physical_Risk_Analysis.md","""
# P140 物理边界

P117 在 40 个选择后结构上比较独立 MatterSim。D2/D4 配对收敛分别 9/12 和 6/12，六对共同收敛的 D4 终态能量均高，均差约 0.093 eV/atom，终态匹配 0/6。DFT 只有 L0 技术结果。训练中所用 NequIP P0 或最终 ALIGNN 与弛豫/DFT 是不同规格的证据。没有完整的独立势全池新标签，D403、D404 及生成臂无法证明跨势物理非劣。

[物理身份与标签](P136_Physical_Data_Audit.md) · [风险校准](P136_Risk_Calibration.md) · [弛豫几何](P136_Relaxation_Metric_Results.md)
""")
    runtime=[]
    for path in sorted((ROOT/"logs").glob("*.resources.txt")):
        lines=path.read_text().splitlines()
        cpu=lambda n:next((x.split(": ",1)[1] for x in lines if n in x and ": " in x),None)
        if not lines:continue
        runtime.append(dict(stage=path.name.split(".")[0],user_s=float(cpu("User time") or 0),
                            system_s=float(cpu("System time") or 0),wall_etime=cpu("Elapsed (wall clock)"),
                            peak_rss_kib=cpu("Maximum resident set size"),exit=cpu("Exit status"),gpu_h=0))
    csv_write(ROOT/"P140_Compute_Ledger.csv",runtime)
    cpu=sum(r["user_s"]+r["system_s"] for r in runtime)
    eq=geo["input"]-sum(v for k,v in geo["status_counts"].items() if k in ("TOKEN_LIMIT","INVALID_TOKEN"))
    save("P140_Compute_Cost_Summary.md",f"""
# P140 成本

实际主机 {socket.gethostname()}、GPU 0 张、0 GPU·h。GPU 驱动不可访问证据在 [设备探针](logs/device_probe.txt)。CPU 主干由本地 .venv 执行。按 GNU time 已结束任务（含保留失败）合计 {cpu/3600:.3f} CPU 核时，任务并行墙钟不能相加或当成 GPU 时间。详见 [成本台账](P140_Compute_Ledger.csv)。

{table_cost(summary,receipt)}

后缀前向按实际调度批次计数。总批前向另加每个启动批次一次条件 prefill 和该批最长提示的逐 Token 批前向，并与提示 Token 行总量核对。适配训练相同 teacher 缓存，每个控制族固定 600 更新。解码统一 96 个请求/臂和最大长度，实际 Token 与后缀算力由表给出。DBS 是确定性强对照，不使用随机 tape 的 draw。

统一重构 {geo['input']} 请求，{geo['unique_jobs']} 个不同的（完整序列＋重构 seed）实际任务，精确复用 {geo['exact_work_reuse']}。P96 同时 16 workers，墙钟 {geo['seconds']:.1f}s。P0 评价 {pr['p0']['n']} 结构、{pr['p0']['failed']} 失败，{pr['p0']['wall_s']:.1f}s。ALIGNN 双属性评价 {pr['alignn']['n']} 结构、{pr['alignn']['failed']} 至少一项失败，{pr['alignn']['wall_s']:.1f}s。端点记录保留所有异常。合批复用使各臂独立串行墙钟不可直接从共享时间宣称。

首轮 P96 冷启动触发守卫，保留全日志。后续对同 SHA 的现成编译权重使用显式本地文件路径，跳过缓存协调路径。该修复不改结构、势、dtype、90 秒每请求预算或评价合同。
""")


def per_method(d, summary, receipts, defs):
    lit=(ROOT/"P140_Literature_Novelty_Audit.md").read_text()
    hs=csv_read(DATA/"history_overlap.csv")
    for n in A:
        p=arm(n)
        status=d[n]
        aids=set(ARMFILES.get(n,()))
        label=NAME[n]
        h=[r for r in hs if any(r["phase"].startswith(f"P{k}_") for k in HISTORY[n][0])]
        top={}
        for r in h:
            if "Decision" in Path(r["path"]).name or r["phase"] not in top:top[r["phase"]]=r
        files="\n".join(f"- {r['phase']} · `{r['path']}` · SHA256 `{r['sha256']}`" for r in top.values())
        refs=[]
        for line in lit.splitlines():
            if line.startswith("| D"):
                domain=line.split("|")[1]
                ids=list(map(int,re.findall(r"D(4\d\d)",domain)))
                if n in ids or ("–" in domain and ids[0]<=n<=ids[-1]):refs.append(line)
        local(p,"Historical_Audit.md",f"# D{n} 历史去重\n\n{HISTORY[n][1]}。\n\n{files}\n\n[完整扫描](../data/history_overlap.csv)")
        local(p,"Literature_Review.md",f"# D{n} 相关工作\n\n核查日期 2026-12-02。\n\n| 方向 | 文献 | 算法 | 对照 | 源码 |\n| --- | --- | --- | --- | --- |\n{chr(10).join(refs)}\n\n[全量原创性核查](../P140_Literature_Novelty_Audit.md)")
        local(p,"Algorithm_Design.md",f"# D{n} · {label}\n\n{DESIGN[n]}")
        local(p,"Experiment_Protocol.md",f"# D{n} 筛选合同\n\n适用 [冻结合同](../Experiment_Protocol.md)。{('生成臂按 96 请求、固定 checkpoint、分组 CI 与同时质量护栏执行。' if aids else '保持 K8、R3 及冻结候选身份，以组成/目标配对。')} 本文件为执行后索引，前注册收据见上级 manifests。")
        local(p,"Implementation.md",f"# D{n} 实现\n\n代码位于 `../src/{SOURCES[n]}`。\n\n[机器裁决](result.json)。[阶段报告](../{SOURCE_PHASE[n]})。")
        curves=[]
        for path in sorted(p.glob("*_curve.csv")):curves.extend(csv_read(path))
        if n==405:
            curves=[dict(status="RUN",step="converged scipy L-BFGS",train_pairs=status["train_pairs"],test_pairs=status["test_pairs"])]
        if not curves:curves=[dict(status="NOT_RUN",updates=0,reason=status.get("reason","无参数方法/冻结推理"))]
        csv_write(p/"Training_Curves.csv",curves)
        raw=pool_rows(summary,('RAW','D4'),ARMFILES[n]) if aids else ""
        local(p,"Pilot_Results.md",f"# D{n} Pilot\n\n{defs[n]}\n\n{raw}\n\n[分项数据](../{SOURCE_PHASE[n]})。")
        ct=status.get("comparisons",[])
        body=controls(status,('RAW','D4')) if aids else stat_table(ct) if ct else "前置门未允许独立训练；留存已实际完成的容量、物理或条件消融。"
        local(p,"Ablation_Results.md",f"# D{n} 消融\n\n{body}\n\n[源结果](result.json)。")
        local(p,"Quality_Diversity_Analysis.md",f"# D{n} 质量与多样性\n\n{defs[n]}\n\n{raw}\n\n完整分子指标、质量护栏、回退与两类分母参见 [阶段报告](../{SOURCE_PHASE[n]})。本轮没有新跨势质量确认。")
        cost=table_cost(summary,{k:receipts[k] for k in ARMFILES[n]}) if aids else f"静态与准入仅 CPU。方向独立墙钟 {status.get('wall_s','以共享任务计')} 秒。"
        local(p,"Compute_Cost.md",f"# D{n} 成本\n\n0 GPU·h。\n\n{cost}\n\n[统一台账](../P140_Compute_Cost_Summary.md)。")
        local(p,"GO_STOP_Decision.md",f"# D{n} 裁决\n\n**{status['status']}**。第一门 {status['gate1']}，系统门 {status['gate2']}。{defs[n]}\n\n结论适用于当前历史标签与实际执行的配置，样本与覆盖限制见 [报告](../{SOURCE_PHASE[n]})。")
        own=[f for f in p.rglob("*") if f.is_file() and f.name!="SHA256SUMS"]
        local(p,"SHA256SUMS","\n".join(f"{sha(x)}  {x.relative_to(p)}" for x in sorted(own)))


def final():
    data=read(WORK/"assembly_receipt.json")
    receipts={k:x["receipt"] for k,x in data["arms"].items()}
    summary={(r["selection"],r["arm"]):r for r in csv_read(WORK/"arm_metrics.csv")}
    geo=read(WORK/"evaluation/work/geometry_receipt.json")
    pr={k:read(WORK/f"evaluation/work/{k}/receipt.json") for k in ("p0","alignn")}
    d={n:read(arm(n)/"result.json") for n in A}
    st=read(DATA/"static_receipt.json")
    counts=Counter(x["status"] for x in d.values())
    status="GO" if counts["GO"] else "CONDITIONAL GO" if counts["CONDITIONAL GO"] else "STOP"
    defs=summary_text(d,status)
    later_reports(d,summary,receipts,geo,pr,st)
    outcome=[]
    for n,r in d.items():
        sel=(gen_only(d,n) if n in ARMFILES else next((c for c in r.get("comparisons",[]) if c["right"]=="B01"),None))
        m=sel["metrics"]["unique_ratio"] if sel else None
        outcome.append(dict(direction=f"D{n}",name=NAME[n],status=r["status"],gate1=r["gate1"],gate2=r["gate2"],
                            summary=defs[n],strong_baseline=sel["right"] if sel else "capacity/label gate",
                            delta_unique_pp=100*m["delta"] if m else None,CI_lo_pp=100*m["ci"][0] if m else None,
                            CI_hi_pp=100*m["ci"][1] if m else None,model_training_seeds=1 if n in ARMFILES else None,
                            gpu_h=0,artifact=str(arm(n).relative_to(ROOT)/"result.json")))
    csv_write(ROOT/"P140_Algorithm_Comparison.csv",outcome)
    csv_write(ROOT/"P140_Directions_Registry.csv",outcome)
    long_form=[]
    all_comps=[("static",c) for c in st["results"]]
    for n,r in d.items():
        c=r.get("comparisons",[])
        if isinstance(c,dict):
            all_comps.extend((f"D{n}/{level}",v) for level,group in c.items() for v in group)
        else:
            all_comps.extend((f"D{n}/static",v) for v in c)
    for stage,c in all_comps:
        for key,v in c["metrics"].items():
            long_form.append(dict(stage=stage,left=c["left"],right=c["right"],metric=key,
                                  paired_groups=v["n"],pools=c["pools"],left_mean=v["left"],right_mean=v["right"],
                                  delta=v["delta"],CI95_low=v["ci"][0],CI95_high=v["ci"][1],
                                  quality_simultaneous_lower=v["lower_simultaneous"],win=v["win"],tie=v["tie"],loss=v["loss"]))
    csv_write(ROOT/"P140_Paired_Metrics_Long.csv",long_form)
    rows=["| 方向 | 结论 | 靶标验证边界 |","| --- | --- | --- |",
          *[f"| {x['direction']} {x['name']} | {x['status']} | {x['summary']} |" for x in outcome]]
    save("P140_All_10_Directions_Results.md",f"""
# P135–P140 十方向综合

共 {counts['GO']} GO、{counts['CONDITIONAL GO']} CONDITIONAL GO、{counts['STOP']} STOP。固定池复用 {st['all_pools']:,} 池，{st['evaluated_combinations']:,} 个组合。新增实际 CPU 生成 {data['total']:,} 请求，16 个策略臂，12 个组成目标，只有冻结骨干训练 Seed 9301。主要效果以失败计入全请求的 E3 唯一结构，以及 D4 三槽唯一结构为主。数据与策略拆分见 [注册表](P140_Directions_Registry.csv)。

{chr(10).join(rows)}

{comparison_table([gen_only(d,i) for i in (407,409,410)])}

系统对照使用同一冻结 MLE+C2+D4，作为当前 CPU Pilot 的主锚。其 D4 有效唯一槽已为 36/36，因而同目标面板的 +3pp 门在算术上不可达到。为避免从另一个指标追溯放行，继续保留原门。未筛候选池仍有空间，也未出现同时超越全部强基线的证据。质量置信下界顺序为合理、形成能、带隙、联合。历史 P115、P116 在各自队列中的结论保留，物理和代理证据分开。
""")
    save("P140_Final_Innovation_Ranking.md",f"""
# P140 第二创新点评估排序

| 诊断排序 | 方向 | 证据边界 |
| ---: | --- | --- |
| 1 | D407 周期事件解码 | 推理机制独立，既有经验线索强，真实系统门 {d[407]['gate2']} |
| 2 | D410 集合边际信用 | 可解释且不稀疏，离线 e2e 系统门 {d[410]['gate2']} |
| 3 | D409 集合偏好 | 上下文反转真实，显式生成优势门 {d[409]['gate2']} |
| 4 | D402 / D405 | 合成表示或固定组合目标可做强基线 |
| 5 | D401 / D406 | 固定池增量被实测上限约束 |
| 6 | D403 / D404 / D408 | 资产或评价门限定，现有结果缺少独立算法效应 |

排序评估可证伪机制的成熟度和完整实效，等同于论文资格的只有双门通过后再作独立三 Seed 确认。保留 D4 为经验证的系统选择模块和论文备用贡献，披露现有 MaxMin 同源及 MatterSim 风险。
""")
    save("P140_Claim_Evidence_Matrix.md",f"""
# P140 结论与证据

| 可写结论 | 最强证据 | 限制 |
| --- | --- | --- |
| D4 已复验的多样性收益保持 | P115、P116 独立队列，主回放 D4−D2 约 +4.95pp 唯一率 | 条件命中属于代理 |
| 精确 MaxMin 余量可量化 | 384 对，最小距离 +.001943，同池唯一率零 | 目标、合格域和 K8/R3 有限定 |
| 学习型多视图未证明独立价值 | 几何 AUC .8141，学习 .6956 | 静态变化未覆盖替代网络 |
| 集合 Attention 接口通过置换 | 三结构平衡参数，同池容量上限 +0.61pp | 缺少已训练模型交互效应 |
| 周期事件对重复具有盲预测信息 | AP .193 vs .030，目标簇配对 | 自由生成结果由另外试验给出 |
| 条件输出有有限形成能响应 | 冻结现有权重，6 次真前向 | 改变最终属性能力未验证 |
| 集合偏好反转与 LOO 信号真实 | 历史独立目标 38/332 反转、LOO AP .698 | 新生成的实效不能由标签直接推出 |
| 新策筛选限制 | 十方向 {counts['GO']} GO，端点和 SHA 完整 | 单模型 Seed、代理，未支持跨势非劣 |
""")
    paragraphs=[]
    for n in (407,409,410):
        c=gen_only(d,n)
        paragraphs.append(f"D{n} 相对 {c['right']} 的 D4 唯一率差 {pp(c['metrics']['unique_ratio'])}pp。四质量护栏判断 {c['quality_ni']}。")
    save("P140_GO_STOP_Decision.md",f"""
# P140 最终裁决 · {status}

1. **精确 D4 剩余多少**。同域最小距离 +0.001943，E3 唯一率同值。全信息同池最多 +0.61pp。
2. **复杂选择器是否超过 D4**。未观察到满足预注册两个门的固定池选集。D402 指纹距离 +0.00483，E3 唯一率不变。
3. **多视图距离**。学习 AUC 0.6956，几何 AUC 0.8141。没有独立系统收益。
4. **Set Transformer**。CPU 只确认置换与接口；固定池容量低于门槛，训练与实证交互增益 NOT_RUN。
5. **周期事件生成**。重复识别前置证据成立，实际解码结论 {d[407]['status']}。{paragraphs[0]}
6. **属性条件训练**。当前只有冻结形成能敏感性测量；可信标签合同未满足，未训练。没有最终属性改善证据。
7. **集合偏好**。真实上下文可翻转偏好，普通 DPO 对照完成。{paragraphs[1]}
8. **集合边际信用**。离线区分信号比 P0 强，最终效用与在线学习分别裁决。{paragraphs[2]}
9. **第二创新**。{('已有方向满足初筛双门，按注册表进入后续确认。' if counts['GO'] else '本轮没有具备充分双门证据、可写作独立第二创新的方法。')}
10. **任务适配边界**。固定 MaxMin/MaxSum、DPP、Facility、Set Attention、DPO、Shapley、LOO/差分奖励均有先例。周期事件及集合上下文设计的任务增量见 [查新表](P140_Literature_Novelty_Audit.md)。
11. **三 Seed 确认**。{('只有通过两个门的方向才进入，先锁定未用目标。' if counts['GO'] else '本轮无双门通过方向，未启动三 Seed 或新 Final 队列。')}
12. **D4 论文定位**。保留冻结 MLE+C2+D4 的已验证系统和 D4 备用贡献；主张限定在质量约束下的代理保持与结构多样性，兼报 P117 的物理风险。

生成 Pilot 是单模型 Seed 和 12 个历史 Discovery 目标，D4 的唯一性天花板为 36/36。结论同样考虑未筛池的多臂检验，不能推广为机制在其他目标上的普遍无效。正式三独立训练 Seed、DFT、跨势物理非劣和跨面板优势均未在本轮确认。计算台账、全部失败和输入身份已留存。
""")
    per_method(d,summary,receipts,defs)


if __name__=="__main__":
    final()
