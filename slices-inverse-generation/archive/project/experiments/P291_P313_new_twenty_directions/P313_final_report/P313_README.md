# P291–P313 第二批 20 项探索

**SECOND_CONTRIBUTION_NOT_FOUND。** 11 STOP、4 INCONCLUSIVE、2 CONDITIONAL GO、3 ENGINEERING_ONLY。C2 第一创新点，D4 系统模块。P290 的历史 I07 独立回补完成，五个旧待测方向保持状态。

- I07 H20 微基准，Dense→合法行 gather→融合 60.33→31.32→13.10 μs。输出头约占冻结 decode 3.13%。
- J06 在留出工作负载上，同序无 TopK/TopP 的 Dense CDF 62.94→12.92 μs。加对等 Triton 后 CUDA 增量 14.57% [14.06%, 15.07%]。 未确认端到端质量或吞吐。
- J14 按目标配对得到 AVX2 合法 mask 降时 58.23% [56.23%, 60.14%]。12 个 P259 目标 11342 步零 mask 分歧，原生前缀和 CIF 流水仍未联调。
- J12 真实单节点 CPU 复放逐位通过；固定间隔 KV 恢复 6.16 ms，完整恢复 1.64 ms。
- compute-2 GPU 2，历史 I07 保守 0.012923 GPU·h，本轮 0.024135 GPU·h。全部新端点、训练和 DFT 计数均为 0。

| 交付 | 文件 |
| --- | --- |
| 决策 | [GO/STOP](P313_GO_STOP_Decision.md) · [第二创新点排序](P313_Second_Contribution_Ranking.md) · [论文建议](P313_Thesis_Recommendation.md) · [声明矩阵](P313_Claim_Evidence_Matrix.md) |
| 20 项结果 | [CSV 总表](P313_20_Directions_Comparison.csv) · [报告](P313_20_Directions_Results.md) · [Transformer/KV](P313_Model_Inference_Results.csv) · [GPU](P313_GPU_Kernel_Results.csv) · [Runtime](P313_Runtime_Results.csv) · [重建](P313_CIF_Reconstruction_Results.csv) |
| 历史与系统 | [I07 及待测项](../P291_baseline_audit/P291_Historical_Backlog.md) · [基线 Profile](P313_System_Profile.md) · [成本](P313_Compute_Cost_Summary.md) |
| 查新 | [参考论文、源码](../P292_literature_audit/P292_Literature_Audit.md) · [重叠核对](P313_Algorithm_Novelty_Audit.md) |
| 统计与质量 | [Top5](P313_Top5_Comparison.csv) · [留出复验](P313_Independent_Confirmation.csv) · [配对区间](P313_Paired_Effects.csv) · [护栏](P313_Quality_Guardrails.csv) |
| 复现 | [初始合同](../manifests/prereg.md) · [确认合同](../manifests/confirmation.md) · [SHA256SUMS](SHA256SUMS) |
| 后续设计 | [第三批候选登记](P313_Next_20_Directions_Registry.csv) |

历史轨迹、实机算子、新端点和生产端到端的证据分别记录。所有 P0–P290 内容保留，P146 Final 未解封。
