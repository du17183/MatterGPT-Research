# 可审计声明边界

| 可写 | 证据 | 限定 |
|---|---|---|
| D01 可以保持 CPU P96 的位级端点，且在 P337 对原生累计降时 | [P338](../P338_d01_p6_fair_comparison/P338_Geometry_Consistency.csv) | P338 对 P6 速度区间跨零 |
| 细粒度依赖复用实测减少同图状态重复计算 | [P339](../P339_computation_dependency_reuse/P339_Strong_Plain_Node_Memo.csv) | 普通节点缓存同命中，新结构的命中率未测 |
| 原生 Stage2 多次有限差分实际访问少部分距离槽 | [P340](../P340_lbfgsb_gfnff_algorithm_analysis/P340_Numerical_Condition.csv) | 局部稀疏不等价于端到端收益 |
| 新组合在开发 test 保持结果，未通过速度门 | [P341](../P341_new_algorithm_pilot/P341_Paired_Effects.csv) | 9 个开发样本，64 个独立样本未运行 |
| 几何诊断可复现 | [几何表](P342_Geometry_Quality.csv) | 没有新增 DFT 或模型质量证据 |
