# P338–P342 · P96 重建与第二创新点

**第二创新点未放行。** P338 24 个开发结构，以及 12 个同请求 warm 复跑。D01 严格复现，冷请求相对 P6 同边界降时 -0.07%（95% CI -9.61% 至 7.87%）。1 条历史挂起请求的 5 个实验臂均达到 90 秒时限。P339 的 DAG 与普通节点缓存同命中。P340 观测 50,953 次 Stage2 目标调用。P341 63 次重建，候选 9/9 保持原生状态、优化和 CIF。相对 D01+sparse 的累计降时 -3.14%（95% CI -19.71% 至 9.23%），P342 的 64 个独立结构按门槛保持封存。整个实验 **0 GPU·h**。

- [最终裁决](P342_GO_STOP_Decision.md) · [D01/P6](P342_D01_P6_Final_Comparison.md) · [P341 效果](../P341_new_algorithm_pilot/P341_Paired_Effects.csv)
- [计算依赖](P342_P96_Dependency_Analysis.md) · [数值求解](P342_LBFGSB_Algorithm_Analysis.md) · [成本](P342_Compute_Cost_Summary.md)
- [论文建议](P342_Thesis_Recommendation.md) · [证据边界](P342_Claim_Evidence_Matrix.md) · [独立未执行说明](P342_Independent_Results.csv) · [摘要](SHA256SUMS)
