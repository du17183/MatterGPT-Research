# P216–P220 AR-Fixed-K2

**BUDGET_LIMITED。** 冻结源码审计和 CPU 原型通过。双机资源检查未发现可用空闲 H20，GPU 持卡 0，CPU P96 与代理冒烟已闭合，真实对照和独立确认均未运行。论文第二创新点尚未获得独立证据。

| 阶段 | 状态 | 证据 |
|---|---|---|
| P216 MatterGen 源码与 MatterGPT 架构 | PASS | [MatterGen 历史与质量审计](P220_Fixed_K2_Source_Audit.md) · [双属性原版架构](P220_MatterGPT_Architecture_Audit.md) |
| P217 AR-Fixed-K2 | CPU PASS | [算法](P220_Branch_Algorithm.md) · [冻结权重 CPU 数值](P220_KV_Cache_Correctness.csv) · [C2 分支隔离](P220_C2_State_Cloning_Tests.csv) |
| P218 Validation 与 Discovery | NOT_RUN | [目标和模型锁](manifests/identities.json) · [事前协议](manifests/pilot_prereg.md) · [资源门](logs/gpu_preflight_final.txt) · [结果状态](P220_Pilot_Results.csv) |
| P219 确认与消融 | NOT_RUN | [独立结果](P220_Independent_Results.csv) · [配对效应](P220_Paired_Effects.csv) · [算法消融](P220_Algorithm_Ablation.csv) |
| P220 裁决 | BUDGET_LIMITED | [决策](P220_GO_STOP_Decision.md) · [原创性](P220_Literature_Novelty_Audit.md) · [主张与证据](P220_Claim_Evidence_Matrix.md) |

保留 16 个 Validation、32 个 Discovery 目标的预注册身份。未训练模型，未改变 C2/D4，未读取 P146 Final。未用 P197/P205/P208 旧资源结果充当本轮独立端点。[工程评价](P217_autoregressive_branch_implementation/evaluation_gate.json)仅用于校验实现，完整 Token、概率、C2 状态、C0 与条件修改后的分支均保留。

[P220 等预算状态](P220_Equal_Budget_Comparison.csv) · [属性证据](P220_Property_Response.md) · [质量护栏](P220_Quality_Guardrails.csv) · [计算成本](P220_Compute_Cost_Summary.md) · [SHA256SUMS](SHA256SUMS)
