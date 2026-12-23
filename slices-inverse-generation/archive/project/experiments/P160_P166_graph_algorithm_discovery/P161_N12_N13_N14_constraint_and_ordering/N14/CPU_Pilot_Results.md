# N14 学习型周期图构造顺序

| 顺序 | C2 replay | 平均累计 log 合法集合 | 相对原顺序差 | 总 Token |
|---|---|---|---|---|
| original | 512/512 | 385.611 | +0.0000 | 72551 |
| static_low_degree_first | 512/512 | 385.564 | -0.0476 | 72551 |
| delay_closure | 512/512 | 384.576 | -1.0356 | 72551 |
| seeded_random | 512/512 | 386.558 | +0.9463 | 72551 |
| train_order_prior | 512/512 | 385.585 | -0.0263 | 72551 |
| mrv_coverage | 512/512 | 387.152 | +1.5406 | 72551 |

与原序相比，简单延后闭合是这六组的经验最低值，改善 0.27%。Train 学习排序先验仅降低 0.0263，MRV 式覆盖更差。未声称已找到全排列 Oracle 最优或生成质量改善。

[N14_Construction_Ordering_Pilot.csv](@PROJECT_ROOT@/experiments/P160_P166_graph_algorithm_discovery/P161_N12_N13_N14_constraint_and_ordering/N14_Construction_Ordering_Pilot.csv)
