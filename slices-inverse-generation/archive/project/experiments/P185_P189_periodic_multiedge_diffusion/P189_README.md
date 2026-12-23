# P185–P189 Periodic Multi-edge Diffusion

**INCONCLUSIVE，当前 PMD 不放行为第二创新点。** 观察区间未同时满足 +3pp 与护栏，现有固定训练 Seed 的证据不足以确认实际增益。P185 原始 B1 57 失败可追溯。分组对照完成四个臂各 24,000 次更新及 64×8 个新组成请求。集合概率 CPU 验证通过，复杂联合预测依照原任务门槛未获训练放行。

| 解码/去噪臂 | 原生与 C2 | 合理 CIF | 合理且唯一 CIF | 步数 |
|---|---:|---:|---:|---:|
| B1_historical | 489/512（95.5%） | 484/512（94.5%） | 409/512（79.9%） | 8 |
| M0 | 428/512（83.6%） | 422/512（82.4%） | 380/512（74.2%） | 8 |
| C1 | 499/512（97.5%） | 493/512（96.3%） | 405/512（79.1%） | 16 |
| C2_random | 486/512（94.9%） | 481/512（93.9%） | 417/512（81.4%） | 32 |
| C3_periodic | 491/512（95.9%） | 487/512（95.1%） | 412/512（80.5%） | 64 |

主要效应 C3 vs iid +1.37 pp，95% CI [-3.12, +5.86] pp；vs 同大小随机分组 -0.98 pp，95% CI [-5.27, +3.32] pp；vs B1 续训 +6.25 pp，95% CI [+2.15, +10.55] pp。总计 0.32252 GPU·h。使用一个继续训练 Seed，历史最优 B1 同新组成回放仅作描述行。旧 Final 仍封存。

[完整裁决](P189_GO_STOP_Decision.md) · [25 项回答](P189_Claim_Evidence_Matrix.md) · [失败归因](P189_B1_Failure_Analysis.md) · [组内依赖](P189_MultiEdge_Dependency_Report.md) · [等预算及功效](P189_Compute_Cost_Summary.md) · [所有成对区间](P189_independent_validation/P189_Paired_Effects.csv) · [逐请求](P189_CIF_Reconstruction_Results.csv) · [SHA256SUMS](SHA256SUMS)。
