# P290 待测工作与独立回补

P290 的 20 项原登记经过原 SHA 清单校验。既有裁决保留。原六个等待 GPU 的方向单列，历史 I07 回补属于 P290，不计入本轮 20 项。

| 原任务 | 本轮状态与证据 |
| --- | --- |
| I07 合法 Token 稀疏输出头 | 历史 GPU 微基准已补测。最大 logit 偏差 4.29e-06，同外给分位选择和 TOP1 无变化。Dense→Gather→融合中位 60.33→31.32→13.10 μs。 |
| I08 GPU 周期图状态转移 | 原 ABI 编译和 CPU 证据保留，原端到端 GPU 对照仍 BUDGET_LIMITED。 |
| I09 mask 分层压缩 | 未重跑原项目，仍 BUDGET_LIMITED。 |
| I10 前向异步重叠 | 未重跑原项目，仍 BUDGET_LIMITED。 |
| I11 CPU/GPU 自适应调用 | 未重跑原项目，仍 BUDGET_LIMITED。 |
| I12 连续批状态调度 | 未重跑原项目，仍 BUDGET_LIMITED。 |

I07 相对普通合法行 gather 的分组配对耗时降幅 57.14% [55.71%, 58.32%]。输出头在冻结 cached decode 中仅占约 3.13%（跨微基准保守量级，完整 E2E 另需实测）。I07 达成算子效率证据，原样不升级为第二创新点。使用 GPU 2 UUID GPU-REDACTED，独立保守记账 0.012923 GPU·h。

[P290_20_Directions_Comparison.csv](../../P268_P290_constrained_generation_second_contribution/P290_final_report/P290_20_Directions_Comparison.csv) · [measurements.csv](../P290_I07_GPU_followup/measurements.csv) · [numerical_guards.csv](../P290_I07_GPU_followup/numerical_guards.csv) · [i07_gpu_ledger.txt](../logs/i07_gpu_ledger.txt)。
