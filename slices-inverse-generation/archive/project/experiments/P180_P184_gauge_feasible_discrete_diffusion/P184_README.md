# P180–P184 GF-Diff

**STOP，当前方案不作为第二创新点。** 固定代表修复了 P179 的硬支持缺口。差分约束求解通过 CPU 真值核对，两种代表均完成实际 H20 训练和独立周期图生成。新增反向约束相对终端 GFS 有局部增量，最终合理率输给固定代表 B1。

| 臂 | 原生+C2 | 合理 CIF | 合理唯一 CIF |
|---|---:|---:|---:|
| B1 | 465/512（90.8%） | 455/512（88.9%） | 403/512（78.7%） |
| B2 | 310/512（60.5%） | 309/512（60.4%） | 283/512（55.3%） |
| B3 | 387/512（75.6%） | 384/512（75.0%） | 353/512（68.9%） |
| B4 | 387/512（75.6%） | 384/512（75.0%） | 353/512（68.9%） |
| B5 | 414/512（80.9%） | 411/512（80.3%） | 377/512（73.6%） |
| B6 | 414/512（80.9%） | 411/512（80.3%） | 377/512（73.6%） |
| B0 | NOT_RUN | NOT_RUN | NOT_RUN |

B6 对 B1 合理 CIF -8.59 pp，95% CI [-14.84, -2.54] pp。B6 对 B4 合理 CIF +5.27 pp，95% CI [+3.32, +7.62] pp。实际 GPU 0.10693 GPU·h。B0 保持 NOT_RUN，冻结 MatterGPT 需要与固定组成任务不同的额外输入。属性扩展及第二和第三训练 Seed 未放行。

- [裁决和护栏](P184_GO_STOP_Decision.md) · [22 问证据表](P184_Claim_Evidence_Matrix.md) · [质量与共同预算](P184_Quality_Comparison.csv)
- [反向支持](P184_P179_Blocker_Resolution.md) · [CPU 正确性](P184_Gauge_Solver_Correctness.csv) · [反向分布](P184_Exact_Probability_Verification.md)
- [完整学习曲线](P184_Training_Learning_Curves.csv) · [逐请求 CIF](P184_CIF_Reconstruction_Results.csv) · [GPU 和 CPU 台账](P184_Compute_Cost_Summary.md)
- [算法消融](P184_Algorithm_Ablation.md) · [相关工作](P184_Literature_Novelty_Audit.md) · [预注册](prereg.md)
