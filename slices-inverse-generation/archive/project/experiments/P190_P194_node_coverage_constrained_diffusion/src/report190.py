"""Summarize confirmed counts, bounded repair and evidence gates."""
from pathlib import Path
import csv
import json
from collections import Counter
from audit190 import ROOT, DATA, A, P184, P189, csv_rows


ARM_NAMES={
    "B0":"P184 历史 B1（旧队列）",
    "B1":"P189 历史 B1（新队列）",
    "B2":"P189 B1 续训",
    "B3":"独立通道",
    "B4":"随机分组",
    "B5":"周期分组"
}


def put(path,text):
    (ROOT/path).write_text(text.strip()+"\n")


def fmt_effect(row):
    return f"{100*float(row['delta_B2_minus_B1']):+.2f} pp，95% CI [{100*float(row['CI95_low']):+.2f}, {100*float(row['CI95_high']):+.2f}] pp"


def run():
    baselines={r["baseline"]:r for r in csv_rows(A/"P190_Current_Coverage_Failure_Analysis.csv")}
    oracle={r["arm"]:r for r in csv_rows(A/"P190_Oracle_Repair_Upper_Bounds.csv")}
    costs={r["arm"]:r for r in csv_rows(A/"P190_Oracle_Cost_Comparison.csv")}
    roll={r["arm"]:r for r in csv_rows(A/"P190_Retraining_Endpoint_Degradation.csv")}
    fx={r["metric"]:r for r in csv_rows(A/"P190_Retraining_Paired_Effects.csv")}
    cal={(r["arm"],r["noise"]):r for r in csv_rows(A/"P190_B1_Frozen_Probability_Calibration.csv")}
    m=json.loads((DATA/"oracle_receipt.json").read_text())
    rows=csv_rows(A/"P190_Failure_Registry.csv")
    assert len(rows)==sum(int(x["F"]) for x in baselines.values())
    assert len(oracle)==2
    counts=["| 基线 | 合理 CIF | 合理唯一 CIF | 所有失败 | 有终端覆盖缺陷 | 覆盖粗上限 |",
            "|---|---:|---:|---:|---:|---:|"]
    for b,x in baselines.items():
        counts.append(f"| {b} {ARM_NAMES[b]} | {x['reasonable']}/512 | {x['unique']}/512 | {x['F']} | {x['F_cover']} | {float(x['F_cover_pct']):.2%} |")
    count_table="\n".join(counts)
    flows=["| 强基线 | 覆盖缺陷 | 通过至少一条原生与 C2 修复 | P96 调用 | 可恢复合理 | 新增合理唯一 |",
           "|---|---:|---:|---:|---:|---:|"]
    for b,x in oracle.items():
        flows.append(f"| {b} {ARM_NAMES[b]} | {x['coverage_failures']} | {x['covered_readout_success']} | {x['P96_attempts']} | {x['F_recoverable']}（+{float(x['oracle_reasonable_gain_pp']):.2f} pp） | {x['gained_unique']}（+{float(x['oracle_unique_gain_pp']):.2f} pp） |")
    flow_table="\n".join(flows)
    checkpoints=["| 基线 | 选中训练步 | 本阶段结构曝光 | 参数量 | 逆过程步数 | Checkpoint SHA256 |",
                 "|---|---:|---:|---:|---:|---|"]
    for b,x in baselines.items():
        checkpoints.append(f"| {b} | {x['training_checkpoint_updates']} | {int(x['exposures_this_stage']):,} | {int(x['n_params']):,} | {x['reverse_steps']} | `{x['checkpoint_sha']}` |")
    limits={b:float(r["F_cover_pct"]) for b,r in baselines.items() if b in oracle}
    free_gain={b:int(baselines[b]["F_cover"])/int(baselines[b]["unique"]) for b in oracle}
    assert all(x<.03 for x in limits.values()) and all(x<.10 for x in free_gain.values())
    put("P190_failure_attribution/P190_Strong_Baseline_Audit.md",f"""
# 六个冻结扩散臂

{count_table}

{chr(10).join(checkpoints)}

B0 与 B1 使用同一冻结权重，评价组成不同。B1–B5 才共享 P189 的 64 个组成，按本次原请求 ID、组成 ID、原始图、权重身份和端点匹配。B3 合理率最高。B4 合理唯一率最高。B1 是 8 步历史效率强参照。续训以原 P184 的 6,000 步权重初始化，B2 继续使用事件槽，B3–B5 迁移原骨干并转成候选通道状态。B3–B5 整个 24,000×32 次训练曝光匹配，噪声单元分别为独立通道、等大小随机分组和端点分组。学习率为 3.5×10⁻⁴。

P189 的 8/16/32/64 步来自验证集登记，冻结模型选中配置已重算。B1 对 B2 的相同步数历史对照可用于续训分析。P189 有同组选取不同反向预算的历史计算重放。本轮只做事后修复，未产生新的跨方法同时间或同步数自由生成实验。不同步数的最终合理率不能用于隔离覆盖机制。续训诊断另有同结构、同噪声 CPU 冻结前向。
""")
    q=cal["B1_historical","0.5"]
    z=cal["M0","0.5"]
    put("P190_failure_attribution/P190_Retraining_Degradation_Analysis.md",f"""
# B1 续训退化

在 P189 同一个 64 组成、512 条请求的配对队列中，B2 − B1 合理率变化 {fmt_effect(fx['reasonable'])}，合理唯一率变化 {fmt_effect(fx['unique'])}。两臂均为 8 步、相同温度等原生采样定义。B1 为 P184 验证选中的 2,000 步，B2 从 P184 6,000 步继续 24,000 次，使用本轮固定训练阶段最后权重，随后独立选反向预算。训练结构索引来自同一认证 Train，噪声均为事件槽独立吸收 MASK、训练 t∈[0.04,1)。B2 从当前权重重置 AdamW，学习率同为 3.5×10⁻⁴。训练种子、优化历史、训练快照和选取规则均含差异，未做控制因果拆分。

| 同一自由生成协议 | 历史 B1 | 续训 B1 |
|---|---:|---:|
| 事件提议耗尽 | {roll['B1']['exhaustion']} | {roll['B2']['exhaustion']} |
| 所有提议中重复三元组被拒比例 | {float(roll['B1']['duplicate_rejection_prop']):.2%} | {float(roll['B2']['duplicate_rejection_prop']):.2%} |
| 完成图的平均边数 | {float(roll['B1']['mean_edges_complete']):.2f} | {float(roll['B2']['mean_edges_complete']):.2f} |
| 完成图的多重边组数 | {float(roll['B1']['mean_multiedge_bundles_complete']):.2f} | {float(roll['B2']['mean_multiedge_bundles_complete']):.2f} |
| 终端节点覆盖失败 | {roll['B1']['coverage_failed_complete']} | {roll['B2']['coverage_failed_complete']} |

可确认的退化主要伴随同一句法读出中更高的重复提议及提前耗尽。终端覆盖差 {fmt_effect(fx['covers_failure'])}，不足以解释合理率差。128 个相同持出组成使用完全同槽掩码。t=0.5 时，槽存在性 Brier {float(q['brier']):.5f}→{float(z['brier']):.5f}，条件真实上游端点/分量的事件联合准确率 {float(q['teacherforced_joint_exact_positive']):.2%}→{float(z['teacherforced_joint_exact_positive']):.2%}。该快照概率指标改善与自由生成退化同时出现。排序槽依赖、自生成上下文和重复拒绝可能不匹配，但没有恢复失败前完整 logits 或相同更新次数的因子实验，不能给优化器、Loss 或分布坍塌独立归因。

[逐组成区间](P190_Retraining_Paired_Effects.csv) · [同状态校准](P190_B1_Frozen_Probability_Calibration.csv)。
""")
    numjobs=sum(int(x["P96_attempts"]) for x in oracle.values())
    spent=m["geometry_memory"]["wall_s"]
    puts=[]
    for b,x in costs.items():
        puts.append(f"- {b} Oracle 实耗 {float(x['oracle_process_seconds']):.2f} 作业秒，新合理唯一 {oracle[b]['gained_unique']}。以历史本臂模型和验证、P96 独立作业秒的均摊成本，同开销约 {float(x['reroll_count_hot_est']):.1f} 次候选，样本留一估计其中 {float(x['expected_reroll_leave_one_out_unique_hot']):.1f} 个可为新合理唯一。")
    put("P190_failure_attribution/P190_Oracle_Repair_Report.md",f"""
# 有限补边 Oracle 与复核

{flow_table}

两条最强臂共 {len([r for r in rows if r['baseline'] in oracle and r['covers_failure']=='True'])} 个终态覆盖缺陷。每请求上限两条合法镜像边，96 条候选入池，最多 24 次冻结原生/C2 筛查，最多 3 次 P96。实际调用 P96 {numjobs} 次，{m['geometry_memory']['workers']} 个工人累计阶段实测 {spent:.2f} 秒（含预热）。生成图固定全部节点、元素和已有边，排除零自环，禁止添同物理边。CIF 合理性按 P96 及解析后组成，合理唯一以同组成现存成功图比对且请求到新等价类最大匹配。该匹配对冻结 matcher 和本次选定代表有效，近似结构等价仍受原容差约束。通过补边的多项失败可能来自嵌入和几何，不能看到覆盖修复就判成功。

排序只使用冻结模型在事后局部 MASK 状态的 CPU 单次预测和合法性。原运行未保存相应逐步 logits。这不是原始反向状态回顾。B4 的末步 t=1/32 略低于旧训练 t 下限。候选排序 −log p 用于有限添加启发式，保留所有试验并在事后择优，结果仅表示被搜索候选中可达的参考收益。未覆盖候选全集的理论成功上限见 P190 主表。

{chr(10).join(puts)}

重抽是同开销的历史分布估计。组成层面用原来的八候选估留一新增概率，未测实际同开销重抽，也未模拟新候选之间的重复冲突。已计入筛查、模型及 P96 逐作业耗时，单条非批量采样和 CPU 冷启动有波动。当前任务是仅组成条件，属性合格唯一为不适用。

[全部编辑与筛查](P190_Oracle_Repair_Attempts.csv) · [逐请求择优](P190_Oracle_Selection_Per_Request.csv) · [重抽口径](P190_Oracle_Cost_Comparison.csv)。
""")
    a,b=oracle["B3"],oracle["B4"]
    put("P190_failure_attribution/P190_GO_STOP_Decision.md",f"""
# STOP — 当前基线的终端覆盖修复不放行

B3 的所有失败即使全部修复，合理率上限为 {float(a['theory_all_fails_pp']):.2f} pp。限制为终端覆盖缺陷后，最宽松仅 **{float(a['coverage_ceiling_pp']):.2f} pp**。B4 的覆盖收益上限为 **{float(b['coverage_ceiling_pp']):.2f} pp**，同样小于 +3 pp。若修复零开销、覆盖缺陷全部转成新合理唯一 CIF，固定时长的最大相对产出增量分别是 **{free_gain['B3']:.2%}** 和 **{free_gain['B4']:.2%}**，均小于 +10%。无需依赖成本外推才能作此停止判断。

{flow_table}

P191 简单补边/度数/训练对照，P192 动态可行性和 CCSS 的模型试验不放行。本文裁决只涉及本协议所识别的失败修复空间。学习改变整个生成分布、使用更少逆步或缩短重建耗时须各自取得独立证据。不存在预先登记且通过的此类附加假设。附件最后一条在 §7.6 截断，后续 P193/P194 未取得可执行规格。总 GPU 用量 0。

[基线审计](P190_Strong_Baseline_Audit.md) · [有限 Oracle](P190_Oracle_Repair_Report.md)。
""")
    put("P194/GO_STOP_Decision.md",(A/"P190_GO_STOP_Decision.md").read_text().replace(
         "[基线审计](P190_Strong_Baseline_Audit.md) · [有限 Oracle](P190_Oracle_Repair_Report.md)。",
         "[基线审计](../P190_failure_attribution/P190_Strong_Baseline_Audit.md) · [有限 Oracle](../P190_failure_attribution/P190_Oracle_Repair_Report.md)。"))
    put("README.md",f"""
# P190–P194 NCD-Diff

**STOP（P190）。** 原生节点覆盖是必要条件。最强合理率臂的覆盖缺陷仅 6 条，最强合理唯一率臂 15 条，即使零成本全修复仍低于预设的 +3 pp 或 +10% 门槛。本轮完成了冻结权重和历史端点认证、覆盖失败归因、两条强基线的有限 CPU Oracle、B1 续训退化诊断。

{count_table}

{flow_table}

新增 GPU 0。Oracle P96 阶段 CPU {spent:.2f} 秒，模型 CPU 单次评分与原生验收单列。未执行 P191/P192 新算法的实际比较。附件在 §7.6 截断，P193/P194 详细实验缺失，后续均用 NOT_RUN 记录。

[裁决](P190_failure_attribution/P190_GO_STOP_Decision.md) · [基线审计](P190_failure_attribution/P190_Strong_Baseline_Audit.md) · [全部失败](P190_failure_attribution/P190_Failure_Registry.csv) · [Oracle 实验](P190_failure_attribution/P190_Oracle_Repair_Report.md) · [续训诊断](P190_failure_attribution/P190_Retraining_Degradation_Analysis.md) · [SHA256](SHA256SUMS)。
""")
    (DATA/"decision.json").write_text(json.dumps(dict(stage="P190",decision="STOP",P191="NOT_RUN",P192="NOT_RUN",
       P193="NOT_RUN_TRUNCATED",P194="NOT_RUN_TRUNCATED",GPU_h=0,oracle=oracle),indent=2)+"\n")

if __name__=="__main__":
    run()
