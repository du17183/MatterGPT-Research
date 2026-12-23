# 可写结论与边界

| 命题 | 数据 | 限定 |
|---|---|---|
| 18/18 冲突图是完全图 | [P349](P352_Jacobian_Sparsity_Analysis.md) | 保守数学支撑；不等于每处的数值 Jacobian 没有零 |
| 有序批减轻梯度开销 | [36 个状态](../P350_derivative_implementations/P350_Vectorized_FD_Results.csv) | B6 相对 D01 局部单梯度中位 2.269 ms 对 9.109 ms |
| 批数值 F 仍全算 | [物化计数](../P351_lbfgsb_integration/P351_Objective_Evaluation_Count.csv) | 12/12 请求和 D01 一致，接口联合调用不能当作一次扰动 |
| 真实整条 P96 的加速及边界 | [P351](../P351_lbfgsb_integration/P351_Paired_Effects.csv) | 12 个开发请求，B6/D01 的累计降时 10.12%（95% CI -7.61% 至 21.50%），不能外推 P146 或系统总时间 |
| 结构和状态复现 | [质量](../P351_lbfgsb_integration/P351_Geometry_Comparison.csv) | B6 固定 matcher 对称等同 9/9，CIF SHA 与力诊断另外保留，未做 DFT |
| 无可确认独立第二点 | [最终裁决](P352_GO_STOP_Decision.md) | 成熟向量化，即使测得正向仍为工程 |
