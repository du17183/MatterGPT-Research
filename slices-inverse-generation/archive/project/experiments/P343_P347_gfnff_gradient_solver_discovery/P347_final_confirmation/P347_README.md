# P343–P347 · P96 数值归因与发现

**第二创新点未放行，GPU 实际用量 0 GPU·h。** P96 数值差分用的是几何拟合目标。现有独立 GFN calculator 可联合返回能量、解析梯度和应力，27 个方向记录已验证接口，无法直接替换 P96。阶段 2 历史 50,953 次目标评价由 49,853 个扰动和 1,100 次梯度基点组成。历史普通精确记忆仅实证 49 次重复点。

20 项逐条有真实最小检查，N01 单轴省工作的想法完成 36 次完整重建。最强同机制 D01 对照下累计时间降 -0.45%（95% CI -5.50% 至 1.76%）；候选有 5 条 CIF 身份变化，64 个独立预留未执行。

- [最终裁决](P347_GO_STOP_Decision.md) · [梯度归因](P347_LBFGSB_Convergence_Analysis.md) · [接口](P347_GFNFF_Source_Audit.md)
- [20 项结果](P347_20_Directions_Results.md) · [配对效果](../P346_twenty_direction_pilots/P346_Paired_Effects.csv) · [论文定位](P347_Thesis_Recommendation.md)
- [CPU 成本和失败](P347_Compute_Cost_Summary.md) · [SHA256](SHA256SUMS)
