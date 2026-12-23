"""Write the final negative-result package from achieved stage evidence."""
from pathlib import Path
from statistics import median
from collections import defaultdict
import shutil
from common import DIR, M, R, ROOT, P410, read, rows, table, md, verify, sha

def pc(val):
    return f"{100*float(val):.2f}%"

def ci(row,col):
    return f"[{pc(row[col+'_lo'])}, {pc(row[col+'_hi'])}]"

def make_table(header, records):
    return "| "+" | ".join(header)+" |\n| "+" | ".join(["---"]*len(header))+" |\n"+"\n".join(
        "| "+" | ".join(str(item) for item in rec)+" |" for rec in records)

def main():
    d2,d3,d4,d5=(DIR[n] for n in (412,413,414,415))
    prereg=verify(M/"prereg.md",(M/"prereg.sha256").read_text().split()[0])
    gate=read(d4/"P414_Frozen_Algorithm_Config.json")
    assert not gate["admitted"]
    decision_hash=verify(d4/"P414_Frozen_Algorithm_Config.json",(M/"holdout_gate.sha256").read_text().split()[0])
    stats=read(M/"development_result.json")
    check=read(M/"engineering_verification.json")
    assert not (R/"policy_holdout_pools.json").exists()
    oracle=read(M/"oracle_gate.json")
    all_arms=rows(d3/"P413_Ranking_Strong_Baselines.csv")
    arms={r["policy"]:r for r in all_arms if r["policy"]!="R4_E3"}
    assert sum(r["admitted"]=="True" for r in arms.values())==0
    assert sum(r["diversity_pass"]=="False" for r in arms.values())==len(arms)-1
    arm_title={
        "A0_full":"全 8 + D4", "fixed_K7":"前 7 + D4", "A4_E1":"3 类即停",
        "A5_E2":"合格且联合命中即停","A7_E4_0.005":"保守 E4",
        "R3_E1_ablation":"预测低成本优先 + E1","R9_E1_ablation":"边际收益排序 + E1",
        "R3_E3":"预测低成本优先 + E3","R9_E3":"边际收益排序 + E3","R9B_E3":"双层 R9B + E3",
    }
    r4_path=d3/"P413_R4_Archived_Confidence_Audit.csv"
    r4=rows(r4_path) if r4_path.exists() else []
    boundaries=rows(M/"budget_replay_event_parity.csv")
    differences=[r for r in boundaries if r["cutoff_same"]=="False"]
    selected_keys=list(arm_title)
    comparison=[dict(name=arm_title[k],scope="P410 development cohort only",p96_calls_per_pool=float(arms[k]["calls"])/3,
                     **arms[k]) for k in selected_keys]
    tbl=make_table(["策略","P96 次数/池","服务降时","合理唯一/槽","联合代理/槽","距全量 D4 的多样性变化 [95% CI]","152 s 合理唯一"],
         [(r["name"],f"{r['p96_calls_per_pool']:.2f}",pc(r["total_service_effect"]),pc(r["unique_per_slot"]),
           pc(r["joint_per_slot"]),pc(r["geometry_relative_effect"])+" "+ci(r,"geometry_relative"),r["n_final_152"])
            for r in comparison])
    copy={
        "P415_Reconstruction_Redundancy.csv":DIR[411]/"P411_Reconstruction_Redundancy.csv",
        "P415_Oracle_Upper_Bound.csv":DIR[411]/"P411_Oracle_Upper_Bound.csv",
        "P415_Strong_Baseline_Results.csv":d3/"P413_Ranking_Strong_Baselines.csv",
        "P415_Algorithm_Ablation.csv":d3/"P413_Algorithm_Ablation.csv",
        "P415_Fixed_Budget_Results.csv":d3/"P413_Development_Budget_Replay.csv",
        "P415_Paired_Effects.csv":d2/"P412_Paired_Effects.csv",
    }
    for name,src in copy.items():
        shutil.copyfile(src,d5/name)
    table(d5/"P415_Fixed_Request_Results.csv",[
         {k:r.get(k) for k in ("policy","name","scope","pools","targets","p96_calls_per_pool","wall","total_service","policy_s",
                              "total_service_effect","total_service_lo","total_service_hi","cost_gate")}
            for r in comparison])
    table(d5/"P415_Quality_Diversity_Results.csv",[
         {k:r.get(k) for k in ("policy","name","scope","valid_per_slot","unique_target","unique_per_slot","eform_per_slot",
                              "gap_per_slot","joint_per_slot","geometry","geometry_relative_effect","geometry_relative_lo",
                              "geometry_relative_hi","unique_pass","joint_pass","diversity_pass","admitted")}
            for r in comparison])
    rows_wall=rows(d3/"P413_Development_Budget_Replay.csv")
    budgets={(r["policy"],int(float(r["budget_s"]))):r for r in rows_wall}
    recovery=[]
    for tag in selected_keys:
        for cap in (76,114,152):
            old=budgets["C0_D01_full",cap]
            base=budgets["A0_full",cap]
            cur=budgets[tag,cap]
            recovery.append(dict(policy=tag,wall_budget_s=cap,C0_same_targets=int(old["reasonable_unique"]),
              C2_B3_full=int(base["reasonable_unique"]),C2_B3_policy=int(cur["reasonable_unique"]),
              delta_vs_C0=int(cur["reasonable_unique"])-int(old["reasonable_unique"]),
              delta_vs_full_C2=int(cur["reasonable_unique"])-int(base["reasonable_unique"]),
              quality_guard=arms[tag]["guard"],source="P410 formal targets, reveal-gated developmental replay"))
    table(d5/"P415_Throughput_Recovery.csv",recovery)
    table(ROOT/"tables"/"development_tradeoff.csv",comparison)
    table(ROOT/"tables"/"fixed_budget_development.csv",recovery)
    missed=[r for r in rows(d2/"P412_Early_Stop_Regret.csv") if r["policy"] in ("fixed_K7","A4_E1","R3_E1_ablation","R9_E1_ablation")]
    reg=[]
    for tag in selected_keys:
        found=[r for r in missed if r["policy"]==tag]
        if not found: continue
        stop=[r for r in found if r["stopped_early"]=="True"]
        reg.append(dict(policy=tag,pools=len(found),stopped=len(stop),guard_misses=sum(r["guard_miss"]=="True" for r in stop),
                        hidden_high_quality=sum(int(r["high_quality_skipped"]) for r in stop),
                        skipped=int(sum(int(r["skipped_candidates"]) for r in stop))))
    table(ROOT/"tables"/"early_stop_regret_summary.csv",reg)
    n=stats["policies"]-1
    wire=dict(status="NOT_RUN",test="policy holdout",reason="None of the development variants passes the diversity bound",
              preregistered_targets=32,actual_test_targets=0,actual_new_generation=0,actual_new_P96=0,gpu_h=0)
    for name in ("Factorial_Results","Strong_Baseline_Results","Fixed_Request_Results",
                 "Fixed_Budget_Results","Online_End_to_End_Results","Quality_Noninferiority","Throughput_Recovery",
                 "B3_D4_Interaction","Paired_Effects"):
        table(d4/(f"P414_{name}.csv"),[wire])
    for name in ("Independent_Confirmation","Online_End_to_End_Results","B3_D4_Interaction"):
        table(d5/(f"P415_{name}.csv"),[wire])
    md(d4,"P414_GO_STOP_Decision.md",f"""
# NOT_RUN · 开发门未放行
新增 {n} 个配置均未达到结构多样性非劣效要求。按协议保留 32 名策略持出目标及其 SHA。持出结果和真实流水线没有启动，GPU 0 小时。该名单来自 P116 的历史持出分布，以未来的策略独立验证为边界。B3 与自适应 D4 的正式交互效应保持未测。
""")
    e1=arms["A4_E1"]
    k7=arms["fixed_K7"]
    spt=arms["R3_E1_ablation"]
    r9=arms["R9_E1_ablation"]
    loss=f"{pc(k7['geometry_relative_effect'])}（95% CI {ci(k7,'geometry_relative')}）"
    ambiguity="、".join(f"{r['policy']} {r['budget']} s 由 {r['scored_unique']} 变为 {r['rerendered_unique']}" for r in differences)
    r4_text=(
        f"完整 R4 未运行。首批真实 logits 的 {r4[0]['targets']} 个开发目标可形成同子集复算。"
        "用逐位置首 EOS 前的 mean raw log-softmax 分数，相对原顺序，R4 服务降时 +0.55%（95% CI [−2.53%, +2.78%]），多样性差 +4.69%（[−0.82%, +10.48%]）。完整数据见 R4 专表。此项为探索性，开发门与持出保持封存。" if r4 else
        "完整的 R4 数据不可得，首批覆盖另见证据记录。")
    md(d5,"P415_README.md",f"""
# P411–P415 定案 · STOP
保留 **C2 为第一创新点、B3 为第二创新点、原始 D4 为默认候选选择**。P411 事后存在足够冗余，P412–P413 的 {n} 个新增策略没有任何一个通过多样性非劣效护栏。独立确认和在线实验按门槛保留 NOT_RUN。

{tbl}

上表为同一 32 目标、三冻结权重的开发集。固定预算计数由历史候选和实测 P96 成本的资源重放得到，按同目标跨权重 E3 去重。固定请求质量采用池级三槽分母。个别预算点复算受调度与运行测时影响，证据位置见计算账本。

- [Oracle 上界](../P411_reconstruction_redundancy_oracle/P411_Throughput_Gap_Analysis.md)
- [强基线](P415_Strong_Baseline_Results.csv) · [成对效应](P415_Paired_Effects.csv) · [固定预算](P415_Fixed_Budget_Results.csv)
- [独立门](../P414_independent_online_confirmation/P414_GO_STOP_Decision.md) · [最终论文建议](P415_Thesis_Recommendation.md)
- [论文图表](../figures/README.md) · [复现与封存](../reproduction/README.md)
""")
    md(d5,"P415_GO_STOP_Decision.md",f"""
# STOP · 保留原 B3
理论 Oracle-Cost 对 C2 有 {oracle['cost_feasible']}/{oracle['cost_pools']} 可行池，不可行池回退全量后，P96 服务时间的可节省上界为 {pc(oracle['cost_upper'])}。这个上界说明问题仍有真实可优化空间。

实际策略未清除质量门。前 7 是最接近过线的简单对照，服务降时 {pc(k7['total_service_effect'])}，多样性相对变化 {loss}。非劣界是 −5%。首次得到三类的 E1 服务下降 {pc(e1['total_service_effect'])}，多样性却变化 {pc(e1['geometry_relative_effect'])}。按相同 E1 停止，SPT 和 R9 在 152 秒均为 {r9['n_final_152']} 个。加外层预测预算的 R9B 在相同 E3 下的产出为 {arms['R9B_E3']['n_final_152']}，R9 为 {arms['R9_E3']['n_final_152']}。重放中没有证据支持新增机制超过强简单基线且保持多样性。

独立确认、实际线上端到端及 B3×自适应 D4 的正式交互为 NOT_RUN。P410 保持自己的裁决。没有新增 GPU 生成、重建或代理模型前向。
""")
    md(d5,"P415_Adaptive_D4_Algorithm.md",f"""
# 自适应 D4
[原理和参考一致性](../P412_incremental_D4_early_stopping/P412_Incremental_D4_Algorithm.md)。

已对 {check['all_subsets']:,} 个真实非空子集按反向到达顺序与冻结 D4 比较。两者的选中 ID 与顺序逐条相同。工程可行和候选决策收益分别判断。E1 适于解释低成本的上限，但开发池的多样性下降使这条规则继续保持探索状态。代理评价只在结果已出现后参与停止。
""")
    shutil.copyfile(d3/"P413_Dual_Level_Budget_Algorithm.md",d5/"P415_Dual_Level_Budget_Algorithm.md")
    md(d5,"P415_Cost_Aware_Ranking_Algorithm.md",f"""
# 成本感知排序
C2 条件下的开发预测用目标分组四折，输入为 Token 数、原子/周期边、覆盖和度分布等可在 P96 之前计算的特征。廉价图距离与最终指纹多样性的折外关联较弱。B3 时间预测 Spearman 约 0.90，但排名误差与决策收益不可互换。D01 与 B3 成本模型预测目标分开，B3 专用模型与 D01 模型转用的误差差异见成本表。同样 E3，R3 得到 {arms['R3_E3']['n_final_152']} 个、R9 得到 {arms['R9_E3']['n_final_152']} 个。两者均未清除结构多样性护栏。

{r4_text}

[预测器](../src/models.py) · [预算重放](../src/replay.py) · [强基线](P415_Strong_Baseline_Results.csv)
""")
    md(d5,"P415_Algorithm_Pseudocode.md","""
# 双层决策实验伪代码

```text
冻结每个条件候选批和 B3 内层数值配置
为生成完成的池计算 Token 与周期图廉价特征
初始化每池已见端点为空，未评价列表为八个候选
在剩余外层时间内循环
    处理实际完成的 P96 和代理/匹配事件
    只把完成结果加入对应池的可见状态
    用原 D4 规则更新最高质量锚点、MaxMin 和不足槽回退
    若停止规则被触发，提交当前结果并记录跳过候选
    否则按固定、随机、成本或条件边际收益规则派发下一项
    由原 B3 执行完整数值工作，保持物理 FG 和终止合同
在时间截止时记录在途候选和已完整提交的结果
按同目标 E3 辨别合理唯一产出
```
""")
    md(d5,"P415_Compute_Cost_Summary.md",f"""
# 计算与保存
开发观察 32 个目标 × 3 权重 × 8 候选 × 2 解码设置，共 1,536 条请求。P96 成本来自身份核验的 P410 实测；本轮新 P96 调用数为 0。原有 P0 与 ALIGNN 结果按端点归档复用。CPU 新工作包括集合重放、双向结构匹配、岭和逻辑模型及绘图。Oracle 分析 {oracle['analysis_s']:.3f} s，开发分析 {stats['analysis_s']:.2f} s。GPU 共 **0 GPU·h**。

P411 分隔揭示前匿名特征和揭示后端点数据。P0/ALIGNN 与指纹服务用历史吞吐摊销。增量匹配和控制器含实际 CPU 检查的开销。重放的单一评价 lane 与 P410 按池聚合的服务模型不同。相同 C0 参照在 76/114/152 秒为 {stats['C0_reference']['76.0']}/{stats['C0_reference']['114.0']}/{stats['C0_reference']['152.0']}，P410 原 C0 为 77/126/176。主比较直接使用本轮同目标、同资源重放的参照。

事件重算 {check['budget_witness_same']}/{check['budget_witness_total']} 个预算格计数重合。{ambiguity or "全部预算格计数相同"}。差异出现在截止附近。复算重新计量了部分控制开销，尚未单独拆定差异的全部来源。初次锁定的效应表保留，差异不改变任何质量护栏结果。计时证据见预算日志。原始 CIF 本地保存覆盖 {check['cif_records']} 条请求、{check['cif_distinct_bytes']} 个不同字节对象。
""")
    md(d5,"P415_Claim_Evidence_Matrix.md",f"""
# 论文声明和证据
{make_table(["拟写表述","证据","边界"],[
("8→3 队列有可利用的重建空间","91/96 可行，Oracle-Cost "+pc(oracle["cost_upper"]),"先知使用全部未来几何，只能作为上界"),
("原 D4 可以按已见状态增量执行",str(check["all_subsets"])+" 子集精确选中身份","已见候选内。更早停止会改变可选集合"),
("直接早停能大幅降低 CPU 服务，且有多样性损失","E1 "+pc(e1["total_service_effect"])+" 降时；"+pc(e1["geometry_relative_effect"])+" 距离变化","P410 开发池重放，历史时间与新策略计时"),
("成本好预测，实际几何增量较难预测","组折外的成本、属性和距离诊断","未建立可靠属性/多样性排序，也无真实端到端收益"),
("新增组合尚不足以升级论文贡献","所有新臂的多样性区间下界未通过","当前策略和数据范围内的开发阴性，对一般方法不作结论"),
("B3 继续是独立创新","P406 严格预算及 P410 同输入位级一致","既有冻结数值合同")
])}
""")
    md(d5,"P415_Second_Contribution_Definition.md","""
# 第二创新点冻结措辞
采用方案 A。第二创新点为**求解语义保持的保序 FP64 批量有限差分与物理评价预算控制方法**。该贡献在晶体几何重建中保持单点浮点运算及归约顺序，依差分变量索引确定性重构梯度，对原生停止和严格物理评价上限分别验证。D4 作为质量与多样性选择模块。主动候选派发、候选级早停和双层调度进入探索与局限章节。
""")
    md(d5,"P415_Thesis_Recommendation.md",f"""
# 论文收口
保留 C2 与 B3，继续用 P410 四臂集成说明每请求产出与固定墙钟之间的取舍。可加入 P411 的冗余上界说明及本轮开发阴性作为一段系统局限。最接近可用的 K7 确有服务时间收益，但多样性非劣效区间跨过既定边界，独立确认因此未放行。固定预算高产出应连同多样性下降呈现。勿以先知上界、成本预测相关性或只看完成数的吞吐宣称第三机制有效。

源码和数据的协议 SHA256 为 `{prereg}`。开发裁决 SHA256 为 `{decision_hash}`。
""")
    md(ROOT,"README.md","""
# P411–P415 · B3 与自适应候选选择

**最终裁决为 STOP。** 96 个开发 C2 池中，91 个存在满足完整 D4 护栏的重建子集。其余池按全量回退时，面向已知结果的子集最优解可节约 58.17% 的 P96 服务时间。开发重放的 29 个新增策略均未通过多样性护栏。独立持出和线上阶段为 NOT_RUN，本轮新增 GPU 用量为 0 GPU·h。

- 结果与论文口径 [实验索引](P415_final_contribution_decision/P415_README.md) · [最终裁决](P415_final_contribution_decision/P415_GO_STOP_Decision.md) · [论文建议](P415_final_contribution_decision/P415_Thesis_Recommendation.md)
- 阶段证据 [P411 事后上界](P411_reconstruction_redundancy_oracle/P411_Throughput_Gap_Analysis.md) · [P412 增量 D4](P412_incremental_D4_early_stopping/P412_Incremental_D4_Algorithm.md) · [P413 双预算](P413_cost_aware_dual_budget_selection/P413_Dual_Level_Budget_Algorithm.md) · [P414 独立门](P414_independent_online_confirmation/P414_GO_STOP_Decision.md)
- 复核 [预注册](manifests/prereg.md) · [论文图表](figures/README.md) · [复现说明](reproduction/README.md)

论文正式贡献为 C2 动态周期拓扑约束解码与 B3 保序 FP64 批量有限差分及物理评价预算控制。默认候选选择使用原始 D4。
""")
    print("Prepared final decision STOP",n,"new full-panel configurations, heldout unopened",flush=True)

if __name__=="__main__":
    main()
