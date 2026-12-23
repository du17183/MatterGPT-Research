# N11 周期图无同构增量生成

| 历史队列 | E2 重复/可解析 | 比率与目标分组 95% CI | 全请求 | 完全相同 Token | 显示规约去重 | 新增跨表示重复 | 全知 Token | 图已完整之后 | 精确比较次数 |
|---|---|---|---|---|---|---|---|---|---|
| P115_C2_MLE | 595/2488 | 23.91% [17.61%, 30.46%] | 2496 | 362 | 380 | 233 | 15.886% | 0.195% | 830 |
| P116_C2 | 6/3026 | 0.20% [0.03%, 0.40%] | 3072 | 4 | 5 | 2 | 0.110% | 0.001% | 30 |
| P159S_BPE | 144/1016 | 14.17% [9.13%, 19.74%] | 1024 | 111 | 115 | 33 | 6.180% | 0.084% | 148 |
| P159S_PEAR | 143/1002 | 14.27% [9.21%, 19.84%] | 1024 | 111 | 112 | 32 | 6.249% | 0.087% | 189 |

- 主队列重复按全部请求为 595/2,496（23.84%），按可解析请求为 595/2,488（23.91%）。分母口径分别保留。测得 830 次精确 E2 判定，未知 0。主队列 E2 分类本身耗时 94.21 秒。P116、BPE、PEAR 各以自身候选池与模型为口径。
- 全知删尾的分母是有效记录的 post-prompt Token 步数，无法换算成 GPU·h。已知整图之后主队列 595 步、P116 仅 6 步，多数也没有安全机会。主队列的重复整图案例各只剩终止步可节省。
- 已知变换 144 组，新规范器可在工作上限内判定 102 组，102/102 规范元组一致，42 组标 UNKNOWN。其中 P10 独立判定还能认证 40 组，其余 2 组也报告 UNKNOWN。三个反例均通过。固定 12 边字母表上 1–5 边的 1,585 个标号边集合，分别得 7、36、115、255、406 个类，零误删类。
- 历史 K8 池的成功端点在 E2 分组内没有观察到多个已评 E3。P10/P120 的几何多解证据限制了结论，实际系统禁止用 E2 自动保留首个 CIF。


[P160_N11_Isomorphism_Test.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P160_N11_periodic_isomorph_free_generation/P160_N11_Isomorphism_Test.csv)、[Canonical_Parent_Exhaustive.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P160_N11_periodic_isomorph_free_generation/Canonical_Parent_Exhaustive.csv)、[P160_N11_Pruning_Results.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P160_N11_periodic_isomorph_free_generation/P160_N11_Pruning_Results.csv)、[Historical_E2_Comparisons.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P160_N11_periodic_isomorph_free_generation/Historical_E2_Comparisons.csv)、[Per_Group_Oracle.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P160_N11_periodic_isomorph_free_generation/Per_Group_Oracle.csv)、[N11_Target_Bootstrap.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P160_N11_periodic_isomorph_free_generation/N11_Target_Bootstrap.csv)
