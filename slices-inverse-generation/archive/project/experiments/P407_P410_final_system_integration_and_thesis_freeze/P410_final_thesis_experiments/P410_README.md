# C2+B3 论文最终实验封存

结论 **CONDITIONAL_GO**。C2 动态约束解码与 B3 保序 FP64 批量有限差分分别为两项论文贡献。D4 参与固定候选选择。本轮实测 CPU，GPU **0 GPU·h**。
| 臂 | 请求 | RAW 合理 CIF | D4 合理 / 槽 | D4 合理唯一 / 槽 | 联合代理 / 槽 | 重放 CIF/min |
| --- | --- | --- | --- | --- | --- | --- |
| A0 | 768 | 64.58% | 85.07% | 78.47% | 81.60% | 70.499 |
| A1 | 768 | 89.06% | 98.61% | 91.32% | 94.44% | 46.940 |
| A2 | 768 | 64.58% | 85.07% | 78.47% | 81.60% | 75.676 |
| A3 | 768 | 89.06% | 98.61% | 91.32% | 94.44% | 52.921 |

- [第五章](P410_Thesis_Chapter_5.md)
- [最终实验摘要](P410_Final_Experiment_Summary.md) · [结论](P410_GO_STOP_Decision.md)
- [固定计算预算](P410_Fixed_Budget_Results.csv) · [逐臂成本](P410_End_to_End_Runtime.csv)
- [论文图索引](P410_Thesis_Figure_Index.md) · [论文表索引](P410_Thesis_Table_Index.md)
- [复现](P410_Reproduction_Guide.md) · [冻结身份](P410_Frozen_Component_Manifest.csv)
