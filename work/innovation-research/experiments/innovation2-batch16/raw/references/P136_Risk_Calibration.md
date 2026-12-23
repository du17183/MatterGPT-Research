# P136 收敛风险诊断

在相同 40 个 P117 选择后端点上，按约化组成 leave-one-group-out。输入 P0 目标误差与 log1p 初始最大力，岭线性拟合后把预测裁到 [0,1]。Brier 由截距基线 0.241010 到两特征 0.197514。P0 误差和初始力与收敛的 Spearman 分别为 -0.4359、-0.5630。以初始力分组有新价值的线索，部署还需要每池可合法取得的力与完整覆盖。风险排序表及不完整性见 [预测](D403_uncertainty_robust_selection/heldout_risk_scores.csv)、[风险—覆盖](D403_uncertainty_robust_selection/risk_coverage_descriptive.csv)。

单模型历史结果没有可估计的模型 epistemic 分布。跨势、概率护栏、可靠性分箱与部署推断均无足够统一标签，鲁棒优化主体训练和自由生成 NOT_RUN。
