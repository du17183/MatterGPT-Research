# P411–P415 · B3 与自适应候选选择

**最终裁决为 STOP。** 96 个开发 C2 池中，91 个存在满足完整 D4 护栏的重建子集。其余池按全量回退时，面向已知结果的子集最优解可节约 58.17% 的 P96 服务时间。开发重放的 29 个新增策略均未通过多样性护栏。独立持出和线上阶段为 NOT_RUN，本轮新增 GPU 用量为 0 GPU·h。

- 结果与论文口径 [实验索引](P415_final_contribution_decision/P415_README.md) · [最终裁决](P415_final_contribution_decision/P415_GO_STOP_Decision.md) · [论文建议](P415_final_contribution_decision/P415_Thesis_Recommendation.md)
- 阶段证据 [P411 事后上界](P411_reconstruction_redundancy_oracle/P411_Throughput_Gap_Analysis.md) · [P412 增量 D4](P412_incremental_D4_early_stopping/P412_Incremental_D4_Algorithm.md) · [P413 双预算](P413_cost_aware_dual_budget_selection/P413_Dual_Level_Budget_Algorithm.md) · [P414 独立门](P414_independent_online_confirmation/P414_GO_STOP_Decision.md)
- 复核 [预注册](manifests/prereg.md) · [论文图表](figures/README.md) · [复现说明](reproduction/README.md)

论文正式贡献为 C2 动态周期拓扑约束解码与 B3 保序 FP64 批量有限差分及物理评价预算控制。默认候选选择使用原始 D4。
