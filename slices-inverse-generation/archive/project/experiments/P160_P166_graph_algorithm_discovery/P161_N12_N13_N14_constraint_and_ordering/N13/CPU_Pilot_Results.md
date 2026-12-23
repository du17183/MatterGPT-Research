# N13 可行后继计数与概率校正

564 个动作计数的对照中，记录到 156 个路径计数与商图类点计数不一致。代表例保留完整的 288 条合法路径却仅 1 个周期商图类，在同一例的一个动作下有 48 条路径、8 个固定表示图和同一个 E2 类。给每个动作均匀权重、按路径数权重和取终点去重，实际定义三个不同的测度。精确枚举有限图已执行。更大的图如要尝试近似计数，应先认证可满足编码和投影 E2，再用留出图测定估计偏差、方差和每步延迟。本轮未发现能达到实用成本的在线估计。

[N13_Path_vs_Quotient_Counts.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P161_N12_N13_N14_constraint_and_ordering/N13_Path_vs_Quotient_Counts.csv)
