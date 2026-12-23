# N15 周期图文法自动归纳

| 字典 | 覆盖/512 | 新事件 | 固定事件 | BPE Token | 事件节省 | 字段节省 | 字典字段 |
|---|---|---|---|---|---|---|---|
| nonperiodic_root_freq | 121 | 30243 | 31197 | 43597 | 3.06% | 1.31% | 896 |
| periodic_freq | 78 | 30483 | 31197 | 43597 | 2.29% | 1.48% | 896 |
| periodic_mdl | 92 | 30559 | 31197 | 43597 | 2.05% | 1.32% | 896 |

字典来自 48,402 个周期三角规则实例。每类都使用 128 条规则。512/512 力求周期边多重集复原，确认 C2 逐 Token 回放。事件单位和 BPE Token 没有等效成本，不可用其比值直接估计模型吞吐。周期频率字典从总字段量 72,551 节约 1,071 字段，扣除仅按字段计的 896 字典字段后为 175（0.24%）。字典序列化/执行开销未计入。

[N15_Heldout_Production_Coverage.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P162_N15_N16_hierarchical_graph_generation/N15_Heldout_Production_Coverage.csv)、[N15_Train_Only_Rule_Dictionaries.json](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P162_N15_N16_hierarchical_graph_generation/N15_Train_Only_Rule_Dictionaries.json)
