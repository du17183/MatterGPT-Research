# 历史与重叠核查

登记 146 个实际历史目录，133 个有可识别的裁决，121 个含可用归档。直接依赖 25 项与冻结哈希匹配。其他目录做登记和文档查重，未逐个重算所有旧数据 SHA。未解封旧 Final。P115 的 C2 源数据在 P113，另有来源勘误。

## N11 周期图无同构增量生成

P10 已有静态 E2 去重。P120 讨论同拓扑的几何多解，P123–P124 给出带周期标签的多重边与规约身份。P109 已验证相同边集的边序会影响 logits。这里新增测试的是规范构造路径和在线剪枝的必要条件。 [voltage_graph.py](../../../experiments/20261121_compute-1_mattergpt_p10/src/voltage_graph.py)、[P120_Symmetry_Equivalence_Analysis.md](../P120_periodic_geometry_feasibility/P120_Symmetry_Equivalence_Analysis.md)、[P109_GO_STOP_Decision.md](../P109_frozen_same_state_prediction/reports/P109_GO_STOP_Decision.md)

## N12 Transformer 引导约束回溯

P73 已拆解终止闭合代价，P75 已验证最小 EOS reserve 方案。PGCD P5 的 RAPG 在其 3,000 请求尺度未发现增量 mask。这里以冻结 C2 条件重新寻找可证的增量。 [feasibility73.py](../P73_c2_failure_mechanism_audit/src/feasibility73.py)、[README.md](../P75_component_aware_reconstruction/README.md)、[P5_GO_STOP_Decision.md](../../../experiments/20261121_compute-1_pgcd_p5/reports/P5_GO_STOP_Decision.md)

## N13 可行后继计数与概率校正

P153 N10 已研究按等价类调整终点分布。这里直接验证精确计数和后继集合重叠，测试无训练计数器的独立价值。 [GO_STOP_Decision.md](../P147_P153_next_generation_algorithm_discovery/N10_equivalence_aware_gflownet/GO_STOP_Decision.md)

## N14 学习型周期图构造顺序

P62、P66、P67 已测试拓扑局部性和节点引用序列化。P109 对边序引起的预测漂移有直接证据。本试点只验证与在线机制有关的合法分支代理。 [P109_GO_STOP_Decision.md](../P109_frozen_same_state_prediction/reports/P109_GO_STOP_Decision.md)、[README.md](../P66_tls_multiseed_replication/README.md)、[P67_final_decision.md](../P67_node_reference_aware_serialization/reports/P67_final_decision.md)

## N15 周期图文法自动归纳

N07/P159 已固定每条边事件化并完成 BPE 评估。N15 的候选是在此上学习多边组合规则，不能把固定事件编码再算一遍。 [GO_STOP_Decision.md](../P147_P153_next_generation_algorithm_discovery/N07_hierarchical_periodic_tokenizer/GO_STOP_Decision.md)

## N16 周期图小接口分解

P75/P96 已处理原生多分量重建和几何族。这里寻找连通图内部可分割接口，难以拆除的全局电压和几何自由度仍保留。 [README.md](../P75_component_aware_reconstruction/README.md)、[README.md](../P96_component_aware_backend_repair/README.md)

## N17 Pareto 前沿约束搜索

P9 已比较性质排序和 Pareto 搜索。N03/P157 已比较前缀晚期干预与等预算 IID，已有 D4 对照。此处复算的固定池 Oracle 明确限制在已有候选上。 [Budget_Oracle_Comparison.csv](../P154_P158_high_potential_refinement/P157_N03L_delayed_value_guided_search/Strong_Baseline_Comparison.csv)、[P140_D4_Oracle_Gap_Analysis.md](../P135_P140_d4_algorithm_enhancement/P140_D4_Oracle_Gap_Analysis.md)

## N18 最小编辑周期图纠错

P153 N02 对有效结构主动局部编辑。本轮从原生 INVALID_STRUCTURE 起步，先要求 E2 真变化和冻结 C2 复验，再由 P96 与两套属性代理重新评价。 [GO_STOP_Decision.md](../P147_P153_next_generation_algorithm_discovery/N02_periodic_graph_editing/GO_STOP_Decision.md)、[README.md](../P96_component_aware_backend_repair/README.md)

## N19 增量验证与 CIF 重建流水线

P10 已测试按精确输入复用。P96 具有按完整有序 SLICES 和重建种子的受守卫入口。P107–P109 已优化推理调度。这里新增的是整数环约束增量查询与冷重建实测归因。 [reconstruction_backend.py](../P96_component_aware_backend_repair/src/reconstruction_backend.py)、[P159S_End_to_End_Timing.csv](../P159_supplementary_validation/P159S_End_to_End_Timing.csv)

## N20 C2 状态感知前缀 DAG

B2 已有连续批处理、活跃行压缩、SlotKV 与取消。各类公开 serving 系统已支持共享前缀。N20 试图找出来自 C2 状态的独立合并机会。 [locked_entrypoint.py](../P108_b2_grouped_prefix_drift/inference/locked_entrypoint.py)、[P109_GO_STOP_Decision.md](../P109_frozen_same_state_prediction/reports/P109_GO_STOP_Decision.md)

[P0–P159 索引](manifests/P0_P159_Historical_Index.csv)｜[历史核验回执](manifests/history_receipt.json)｜[主队列身份](manifests/source_scope_clarification.md)
