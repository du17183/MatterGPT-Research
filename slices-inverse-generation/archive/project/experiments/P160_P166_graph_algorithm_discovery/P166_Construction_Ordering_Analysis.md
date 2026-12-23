# N14 学习型周期图构造顺序

## 适用问题与历史边界

通过选择边的生成顺序降低约束分支数，保留目标图与 Token 总数。

P62、P66、P67 已测试拓扑局部性和节点引用序列化。P109 对边序引起的预测漂移有直接证据。本试点只验证与在线机制有关的合法分支代理。 [P109_GO_STOP_Decision.md](../P109_frozen_same_state_prediction/reports/P109_GO_STOP_Decision.md)、[README.md](../P66_tls_multiseed_replication/README.md)、[P67_final_decision.md](../P67_node_reference_aware_serialization/reports/P67_final_decision.md)

## 数学模型

对同一完整图的合法边顺序 π，计算 B(π)=Σ_t log |A_C2(prefix_t)|。这是沿该路径的合法集合大小之和，不是模型交叉熵或搜索展开量。

## 算法与正确性

原边序、固定低度、延后闭合、随机、最少剩余值式覆盖和 Train 排序先验。只对已知图重排完整边，保持端点、标签、条件和最终长度。

边多重集一致且每步冻结 C2 replay 成功才保留。按全图终态度数选边的先验依赖未来信息，只能用于离线编排。模型生成价值需要独立测量。

## 协议

2,400 条 Train 建简单排序先验。512 条冻结 Validation、六种顺序、每臂相同长度。无需通过旧 Final 拟合。

## CPU 与历史结果

| 顺序 | C2 replay | 平均累计 log 合法集合 | 相对原顺序差 | 总 Token |
|---|---|---|---|---|
| original | 512/512 | 385.611 | +0.0000 | 72551 |
| static_low_degree_first | 512/512 | 385.564 | -0.0476 | 72551 |
| delay_closure | 512/512 | 384.576 | -1.0356 | 72551 |
| seeded_random | 512/512 | 386.558 | +0.9463 | 72551 |
| train_order_prior | 512/512 | 385.585 | -0.0263 | 72551 |
| mrv_coverage | 512/512 | 387.152 | +1.5406 | 72551 |

与原序相比，简单延后闭合是这六组的经验最低值，改善 0.27%。Train 学习排序先验仅降低 0.0263，MRV 式覆盖更差。未声称已找到全排列 Oracle 最优或生成质量改善。

[N14_Construction_Ordering_Pilot.csv](P161_N12_N13_N14_constraint_and_ordering/N14_Construction_Ordering_Pilot.csv)

## 裁决

STOP。当前学习顺序几乎未降低合法分支代理，简单启发式最好的变化也小。没有足够理由启动同机制的再训练。
