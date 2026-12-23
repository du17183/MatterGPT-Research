# 可写入论文的证据边界

| 断言 | 证据等级 | 证据 |
|---|---|---|
| MatterGen 原 Fixed-K2 的定义与迁移接口 | 已直接核查 | [源码及 C1 证据](P220_Fixed_K2_Source_Audit.md) |
| 随条件变化重新预填的必要性 | 已直接核查 | [模型审计](P220_MatterGPT_Architecture_Audit.md) |
| 一个冻结 CPU 参考序列可保持 RNG、缓存及 C2 约束，失败回退保留 C0 | 已直接核查 | [缓存](P220_KV_Cache_Correctness.csv) · [状态](P220_C2_State_Cloning_Tests.csv) · [回退](P217_autoregressive_branch_implementation/P217_Reference_Fallback_Tests.csv) |
| 共享前缀节约了此工程轨迹的一部分逻辑前向 | 已直接核查 | [工程成本](P217_autoregressive_branch_implementation/P217_Compute_Accounting.json) |
| 目标偏移提高属性控制、共享前缀提高等时吞吐 | 未核查 | [Pilot 状态](P220_Pilot_Results.csv) · [算力门](logs/gpu_preflight_final.txt) |
| C0 回退保护真实材料质量或新颖性 | 未核查 | 工程护栏只约束列出的可观测量，没有独立确认 |
| 具备可替代当前论文第二创新点的独立收益 | 未核查 | [决定](P220_GO_STOP_Decision.md) |
