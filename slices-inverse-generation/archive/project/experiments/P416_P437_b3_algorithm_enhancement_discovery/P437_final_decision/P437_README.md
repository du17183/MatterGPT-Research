# P416–P437 · B3 保持原样

CPU 首检覆盖 20 个方向。初步裁决为 ALREADY_COVERED 3 · CONDITIONAL_GO 1 · ENGINEERING_ONLY 8 · STOP 8。历史复用和新测分开。B16 进入完整开发；强对照为不跨批缓存常量的常规 NumPy 批转换。 未通过完整开发门，独立确认 NOT_RUN。 本轮使用 0 GPU·h。

| 协议 | 参照 | 严格一致 | 进入 Stage 2 | 写出 CIF | 完整 P96 降时与 95% CI | 过门 |
| --- | --- | --- | --- | --- | --- | --- |
| hard | original | 12/12 | 12/12 | 12 | +6.16% [-3.12%, +14.29%] | False |
| hard | broadcast | 12/12 | 12/12 | 12 | +0.06% [-6.24%, +5.85%] | False |
| native | original | 12/12 | 12/12 | 12 | -8.83% [-22.33%, +4.42%] | False |
| native | broadcast | 12/12 | 12/12 | 12 | -1.41% [-8.99%, +5.72%] | False |

- [20 项对照](P437_20_Directions_Comparison.csv) · [CPU 原始汇总](P437_CPU_Pilot_Results.csv) · [最终裁决](P437_GO_STOP_Decision.md)
- [贡献排序](P437_Second_Contribution_Ranking.md) · [论文措辞](P437_Thesis_Contribution_Recommendation.md) · [复现步骤](../reproduction/README.md)
