# 历史协议注册表

| 阶段 | Checkpoint/划分 | 组成与分母 | 结构与评价协议 | 可用结论 |
| --- | --- | --- | --- | --- |
| P15 | 三任务冻结早期权重 | 固定任务目标；重放 900 历史请求；60/臂 Pilot | P14/15 后端，代理与复验混不汇总 | 396 缺节点覆盖；17/24/50/53 合理结构 |
| P16 | 三任务×训练 42/43/44 | 每臂 300、六臂；配对采样 seed | 旧 P14 重构，失败留请求分母；任务×种子分层 bootstrap | C0=101/300，C2=244/300；串行吞吐门未过 |
| P30 | A：同 P14 九检查点；B：另外课程权重 | A 每臂 300，独立配对 RNG，首 EOS 回读；B 不合并 | A 的 24-worker 实测吞吐；固定旧几何与代理；确认队列分开 | A C0 83/300 vs C2 247/300；早期多样性护栏未通过 |
| P111 | 单个冻结 MLE，多推理流 | 160 不同组成，3 流；K8、R3，1,440 输出槽/臂 | P96、P0 NequIP-OAM-L、ALIGNN E/G；E3 与结构指纹；目标 bootstrap | 同池选择首次通过；验证集调 D3，正式集不调 |
| P112 | 兼容性与 PRA/K2 旧/冻结模型 | 固定组成同预算交叉应用，REVA 另立训练/生成 | 按目标／权重配对；沿用外部代理和结构规则 | D4 在 PRA 池通过；REVA 未过独立自由生成准入 |
| P113 | MLE/PRA-MLE/K2/PRA-K2 各 3 训练 seed | 104 固定组成；均 C2；K8/R3；9984 候选端点 | 同 P111 的冻结评价；目标和训练 seed 区间分报 | D4 在三者组合保持收益；无正三阶交互证据 |
| P114 | 复用 P113 同一模型、同一 seed | 同 C2、等训练更新和主标签；零新增生成 | 代理、E3 及端点重算；不当作等训练时钟 | K2 未筛池合理 +2.32 pp；最终收益未确认 |
| P115 | P113 冻结 MLE，step 2000，9301–9303 | 104 历史固定组成，K8/R3；2496 候选/解码，各臂 936 槽 | P96/P0/ALIGNN；B2 FP32；同请求配对，目标 bootstrap，质量同时区间 | 整系统通过；历史 C2 池复用，C0 补齐；没有正交互证据 |
| P116 | 与 P115 同权重 | Alexandria A/B；32 Pilot、128 封存正式目标，K8/R3 | 同 P115 合同；与训练 seed 区间分开；A/B 单列 | 正式判定见结果；独立目标不等于独立模型/元素 |
| P117 | 仅冻结果 CIF，CPU MatterSim5M | 同组成同目标 D2/D4，另分层诊断 | 独立势、固定 FIRE/cell 与匹配；小样本配对；DFT 单独申请条件 | 未运行新生成；物理结论与代理结论分列 |
| P118 | 只读冻结候选池 | C2 历史对应；D4 K8/R1–4 同池 | 目标配对 bootstrap；不补大型生成 | 完整策略、已测增量与未识别的独立组件分开 |

P16 的 C0/C2 比例为 33.67%/81.33%，P30-A 为 27.67%/82.33%，P115 未选池为 76.20%/92.79%。P16/P30 重建前从模型自由生成组成，P115 已输入晶系及元素声明，所以主要考察边和终止。旧生成到 415 步后固定读出，P30 的首 EOS 修正、生效随机流、阶段预算及后端均单独记账。P115 与 P116 开跑前固定请求与 64 位 tape，C2/D2 与 C2/D4 完全共享候选池。表中样本量为条件/请求/输出槽的不同层级，绝不视为独立模型数。

早期阶段的合理端点依其冻结 SLICES 及几何口径。P111 后选择侧沿用 `metrics111` 的合理 CIF 与要求组成匹配、对称 StructureMatcher E3、周期结构指纹及几何簇 (.20)。质量评分用冻结 P0 形成能误差，报告口径用 ALIGNN（形成能 ±.35 eV/atom、参考带隙 ±.50 eV），失败占固定槽。早期代理和指纹使用各自脚本。只有同一协议的比较有直接百分点含义。

- [P15_constraint_decoding_experiment](@PROJECT_ROOT@/p15_20261122/reports/P15_constraint_decoding_experiment.md)、[P16_decision](@PROJECT_ROOT@/experiments/P16_constraint_validation/reports/P16_decision.md)、[P30_decision](@PROJECT_ROOT@/experiments/P30_constrained_curriculum/reports/P30_decision.md)
- [P111_Experiment_Protocol](@PROJECT_ROOT@/experiments/P111_diversity_preserving_generation/reports/P111_Experiment_Protocol.md)、[P112_Final_Innovation_Decision](@PROJECT_ROOT@/experiments/P112_algorithm_combination_reva_audit/reports/P112_Final_Innovation_Decision.md)、[P113_Experiment_Protocol](@PROJECT_ROOT@/experiments/P113_pra_k2_d4_triple_combination/reports/P113_Experiment_Protocol.md)
- [P114_GO_STOP_Decision](@PROJECT_ROOT@/experiments/P114_c2_k2_incremental_benefit/reports/P114_GO_STOP_Decision.md)、[P115_Checkpoint_Verification](@PROJECT_ROOT@/experiments/P115_c2_d4_integrated_validation/reports/P115_Checkpoint_Verification.md)、[P116_Historical_Target_Audit](@PROJECT_ROOT@/experiments/P116_independent_target_generalization/reports/P116_Historical_Target_Audit.md)、[P117_Sampling_Manifest](@PROJECT_ROOT@/experiments/P117_independent_physical_quality/P117_Sampling_Manifest.csv)、[P118_replay_protocol](@PROJECT_ROOT@/experiments/P118_ablation_complexity/P118_replay_protocol.md)
