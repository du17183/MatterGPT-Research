from pathlib import Path
import math

from shared import DATA, ROOT, arm, csv_read, csv_write, read


def save(filename, body):
    p=ROOT/filename
    with p.open("x") as f:f.write(body.strip()+"\n")


def dist(v):
    return f"{v['delta']:+.6f} [{v['ci'][0]:+.6f}, {v['ci'][1]:+.6f}]"


def pp(v):
    return f"{100*v['delta']:+.2f} [{100*v['ci'][0]:+.2f}, {100*v['ci'][1]:+.2f}]"


def stat_table(items):
    lines=["| 方案 − 对照 | 合理 pp | E3 唯一 pp | 指纹均距 | 最小距离 | 联合代理 pp | 质量回退 pp |",
           "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for c in items:
        v=c["metrics"]
        lines.append(f"| {c['left']} − {c['right']} | {pp(v['valid'])} | {pp(v['unique_ratio'])} | "
                     f"{dist(v['geometry'])} | {dist(v['min_pairwise'])} | {pp(v['joint'])} | {pp(v['fallback_rate'])} |")
    return "\n".join(lines)


def main():
    st=read(DATA/"static_receipt.json")
    cap=read(arm(406)/"result.json")
    b={r["left"]:r for r in st["results"]}
    by=cap["capacity"]["metrics"]["unique_ratio"]
    save("P135_Static_Selection_Oracle.md",f"""
# P135 固定池精确枚举

来自 P111、P112、P113、P115、P116 的 {st['all_pools']:,} 个已认证 K=8 池，合计 {st['all_pools']*8:,} 次历史请求。精确枚举 {st['evaluated_combinations']:,} 个三元组。主比较用 P116 128 目标各三冻结 Seed，共 {st['primary_pools']} 个成对池，保留每个槽的成功和失败。其他队列按来源、模型、解码和 Seed 分层。P115 的 C2 关联 P113 的 MLE，避免重复作独立证据。P111 K4 和 P112 REVA K3 保存在原始审计，未并入固定 K8/R3。原始请求与结构由记录 ID、目标、Seed、draw 和文件 SHA 对齐。

冻结 D4 先保留 P0 误差不超过 0.35 eV/atom 的合格候选与质量锚点，再逐步最大化到已选者的最小结构距离，候选不足按冻结排序回退。B02 精确式为在同一域对三元组最大化最小距离，B03 用距离和，B04 用质量加权、PSD 投影后核的 logdet，B05 用池内代表性覆盖，B06 相对 D2 施加固定平均/尾端质量域。E3 Oracle 事后使用四项逐池独立评价及结构等价信息。按组成目标簇 bootstrap 20,000 次。表内双侧 95% CI，实际放行另用多重比较及四护栏。

{stat_table(st['results'])}

同锚点 ExactMaxMin 的最小距离增量 {dist(b['B02']['metrics']['min_pairwise'])}。同池离线真值 E3 上限为 {100*by['right']:.4f}% → {100*by['left']:.4f}%，增量 {pp(by)} pp。松开任何模型限制仍须满足同一最终输出槽分母。当前历史面板的 100% 算术上限还剩 {100*cap['absolute_system_ceiling_for_new_generators']:.4f} pp；此值仅对该面板与冻结基准成立。

逐池选择、档位、时间与种子见 [逐池记录](data/static_selected.jsonl.gz)、[分层汇总](data/static_by_cohort_seed.csv)、[枚举曲面](P135_Quality_Diversity_Pareto.csv)、[源清单](data/pool_sources.json)。
""")
    for n,text in {401:"D401 以 P0 误差池内 MAD 调整均值容忍额度，截在固定上限以内，同时保留 D2 可行域的最差误差和数量限制。降低回退计数反映换了可行域及处理流程，需看实际质量和唯一性。相对同域 B06 也未得到正向唯一性增量。",
                   402:"D402 以 0.50×平均分离度、0.30×代表覆盖、0.20×最小分离度、−0.15×局部离群半径定义目标，保持同质量域，比较 Facility、MaxSum、DPP 和 D4。平均指纹距离略升，唯一率持平。",
                   405:"D405 用几何距离、周期图不变量相异度及交互项、P0 误差差，训练类别加权 L2 logistic。66,435 对训练，8,914 对 Discovery，318 对 E3 等价。置换、翻转和 gauge 烟测通过。E3 区分 AUC 几何 0.8141、拓扑 0.6020、固定融合 0.6500、学习 0.6956。实际选择时只换多样性距离。回退字段首次归档后已按实际 trace 更正，选择和主指标相同。"} .items():
        r=read(arm(n)/"result.json")
        save(f"P135_D{n}_Results.md",f"# D{n} 结果\n\n{text}\n\n{stat_table(r['comparisons'])}\n\n结论 **STOP**。两个预注册门均未通过。")
    save("P135_GO_STOP_Decision.md","""
# P135 裁决

D401、D402、D405 均 STOP。精确组合对最小距离有可测的小增量，真实等价唯一率受到固定池上限约束。保留精确算法作为今后的 K8/R3 强基线，并同时保存 D4 作为已验证系统的默认选择器。

P116 主池 D4 质量回退 4.51%。P111 的 36.46% 属于不同队列，两者同时保留。两组给出各自协议和分母，避免用历史较高回退率推断所有现行应用。
""")
    p=read(DATA/"physical_audit.json")
    q=read(DATA/"physical_pairs_summary.json")
    save("P136_Physical_Data_Audit.md",f"""
# P136 物理标签可用性

本轮复核 P95 重构回放和 P96 后端回归。它们可提供解析、重构与力场兼容性证据，无法与 P117 独立弛豫组成同一训练标签。详细行数、状态和 SHA 见 [档案表](data/physical_archive_scope.csv)。

P117 核实 {p['n']} 个输入 CIF 及实际存在的弛豫 CIF 的 SHA，覆盖 {p['composition_groups']} 个组成组。收敛 {p['all_converged']}/{p['n']}。{p['n_pairs']} 个同组成 D2/D4 配对中，D2 {q['D2_converged']}/12、D4 {q['D4_converged']}/12 收敛。归档的是经过选择的子面板，缺少逐 K8 全池和失败的完整标签覆盖。DFT 有两个 L0 技术单点，L2 认证为零。本轮新增 DFT 和独立势弛豫为零。
""")
    save("P136_Risk_Calibration.md",f"""
# P136 收敛风险诊断

在相同 40 个 P117 选择后端点上，按约化组成 leave-one-group-out。输入 P0 目标误差与 log1p 初始最大力，岭线性拟合后把预测裁到 [0,1]。Brier 由截距基线 {p['brier_intercept']:.6f} 到两特征 {p['brier_two_feature']:.6f}。P0 误差和初始力与收敛的 Spearman 分别为 {p['risk_descriptives']['P0_error']['spearman_vs_converged']:+.4f}、{p['risk_descriptives']['before_Fmax_eV_A']['spearman_vs_converged']:+.4f}。以初始力分组有新价值的线索，部署还需要每池可合法取得的力与完整覆盖。风险排序表及不完整性见 [预测](D403_uncertainty_robust_selection/heldout_risk_scores.csv)、[风险—覆盖](D403_uncertainty_robust_selection/risk_coverage_descriptive.csv)。

单模型历史结果没有可估计的模型 epistemic 分布。跨势、概率护栏、可靠性分箱与部署推断均无足够统一标签，鲁棒优化主体训练和自由生成 NOT_RUN。
""")
    save("P136_Relaxation_Metric_Results.md",f"""
# P136 弛豫一致性度量

12 对中共同收敛 {q['jointly_converged']} 对，其中 {q['relaxed_pairs_matched']} 对在弛豫终态被官方匹配器判为相同结构。D4−D2 的终态能量差均为正，均值 {q['mean_Eafter']:+.5f} eV/atom，范围 [{q['min_Eafter']:+.5f}, {q['max_Eafter']:+.5f}]。这一结论有共同收敛筛选和靶标选择条件。

D404 训练需要至少 40 个同口径共同收敛正负对和独立组划分。只有 6 个终态真值可用，学习弛豫同一性距离、原生几何距离比较和 D4 系统评价 NOT_RUN。原始后端匹配和周期图同构不可代替此标签。详见 [配对表](D404_relaxation_consistent_metric/physical_same_composition_pairs.csv)。
""")
    save("P136_GO_STOP_Decision.md","""
# P136 裁决

D403、D404 均 STOP，范围是历史资产和当前物理合同。D403 保留小样本收敛风险线索。D404 保留共同收敛配对。外部代理非劣，弛豫收敛和 DFT 各有独立证据等级。当前 D4 缺乏确认性的物理质量非劣证据。
""")
    lines=["| 架构 | 参数量 | 置换前后组合分数最大差 | 训练 |","| --- | ---: | ---: | --- |"]
    for x in cap["permutation_smoke"]:
        lines.append(f"| {x['architecture']} | {x['params']} | {x['combination_order_error']:.3g} | NOT_RUN |")
    save("P137_Set_Transformer_Implementation.md",f"""
# P137 集合模型接口

以 8 个数值向量模拟候选，三种小网络评分全部 56 个三元组。逐点 MLP 无池上下文，DeepSets 使用同池均值，Attention 用池元素间注意力。实例分配的总参数量一致；部分分支未启用，比较不覆盖实际参与训练的参数量。公共组合头读取池均值，无法单独证明点式处理的优劣。验证重排候选后，反映射对应集合的分数一致。

{chr(10).join(lines)}

代码 [ceiling.py](src/ceiling.py)。结构输入、监督和部署都没有新增候选信息。模型间实用交互还需要独立结构标签与可用改善空间。
""")
    csv_write(ROOT/"P137_Training_Curves.csv",[
        dict(architecture=r["architecture"],status="NOT_RUN",updates=0,
             reason="full-information fixed-pool unique upper bound < +3pp") for r in cap["permutation_smoke"]])
    save("P137_Set_Selection_Results.md",f"""
# P137 可证上限

同池 3 个输出的唯一结构数最多为 min(3, 池内合理 E3 类数)。穷举全部三元组得到同一上限。完全释放质量与锚点限制，历史主面板的唯一率仅增加 {pp(by)} pp。等预算 D4 质量版本同样触顶。交互网络的独立标签即使完全可知，也达不到此面板上 +3pp 的系统门。
""")
    save("P137_Ablation_Results.md","""
# P137 消融与测试边界

置换合同覆盖点式、平均聚合和元素 Attention。分配参数量均为 4,417，各分支启用的参数量不同。公共组合头读取池均值。随机初始化未看 CIF 或验证标签。监督类型、位置编码、点式 versus Attention 的收益消融 NOT_RUN。由精确全信息上限停止继续训练，现有证据没有给出 Set Transformer 的生成或选择收益。
""")
    save("P137_GO_STOP_Decision.md","""
# P137 裁决

D406 STOP。数学上限只涵盖固定 K8/R3 同池任务。换池、改变输出分母或改为物理真值目标需要重新预注册，不能用来改判本轮。
""")
    d=read(arm(408)/"result.json")
    save("P138_Condition_Response_Audit.md",f"""
# P138 冻结模型条件响应

固定 9301 权重 {d['model_sha']}、12 个组成和晶系相同的配对输入，形成能条件取中心值 ±0.35 eV/atom，实际执行 6 次物理前向。三个前缀位置 mean TV 为 {d['eform_steps']['prefix']:.6f}、{d['eform_steps']['prefix+8']:.6f}、{d['eform_steps']['prefix+32']:.6f}。采样接口对新增带隙键返回 `{d['bandgap_schema_rejection']}`。因此当前主模型能接收形成能，参考带隙是后验评价字段。TV 只能说明预测被条件影响。

历史 P17 Cross-Attention、P21/P22 RBF、P40 条件与组成、P42 同组成残差、P76 BSP、P82 监督规模已有查重。此次固定同一个 checkpoint 和同一前缀变因。详见 [配对结果](D408_counterfactual_condition_training/paired_frozen_condition_logits.csv)、[历史表](data/history_overlap.csv)。
""")
    a=d["label_admission"]
    save("P138_Counterfactual_Training.md",f"""
# P138 反事实条件训练

{a['n_sources']:,} 个可绑定源结构的双属性标签，包含 P81 已接纳 {a['P81_admitted_rows']:,} 行。固定最低形成能差异 0.35 eV/atom 与带隙差异 0.50 eV，按同组成、同晶系、不同 CIF SHA，找到 {a['candidate_pairs']} 对、{a['candidate_groups']} 组。能逐结构确认同计算协议的组为 {a['verified_protocol_groups']}，低于 64 组门槛。缺少可认证的泛函、能量修正与具体计算任务身份。

拟议交叉负样本目标为 `L_MLE + λ softplus(−[ℓ(xa,ca)−ℓ(xa,cb)+ℓ(xb,cb)−ℓ(xb,ca)])`，序列对数概率按长度归一。等计算量 MLE、可信负条件、同组成交叉匹配和 D2/D4 生成消融均 NOT_RUN。D408 STOP。现有 12 个前缀只能支持条件敏感性的局部描述。详见 [标签表](D408_counterfactual_condition_training/same_composition_property_pairs.csv)。
""")
    g=read(arm(407)/"causal_gate.json")["statistics"]["8"]
    save("P138_Structure_Event_Decoding.md",f"""
# P138 周期事件解码

从 C2 合法支持读取原子、端点、已完成周期边和镜像。只在原本将提交完整边的 image 位置计算新增 motif，依据此前已完成且自然 EOS 的候选，减去最高包含度乘 0.35。每个事件不调用额外模型前向。对照包含原生 C2、temperature 1.05、top-p .80、token 频次惩罚、八组宽一的 DBS。图描述用已提交前缀与之前的序列，重构及 E3 只用于评价。

固定第 8 个已完成边，在 {g['n']:,} 对历史前缀与端点、{g['all_groups']} 个组上，StructureMatcher 重复标签阳性 {g['positive']} 对。事件 AP {g['AUPRC_event']:.6f}，Token AP {g['AUPRC_token']:.6f}，差 {g['effect']:+.6f}，95% CI [{g['CI95'][0]:+.6f}, {g['CI95'][1]:+.6f}]。同来源上的其他边位置只作描述。前缀相似度预测重复的能力属于机制诊断。

自然 EOS 的生成路由和温度核验见 [真实解码入口](src/generation.py)。首次 C2 对象无 `atoms` 属性，保留旧失败日志。修复通过已提交元素词构造状态，只单独重跑失败 Event 臂，既有对照输出不变。冻结 C2 零修饰记录的 mask、logits、draw 聚合及 Token 局部逐位一致，见 [对照](data/model_pilot/native_parity.json)。
""")


if __name__=="__main__":
    main()
