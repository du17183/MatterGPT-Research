# P135–P140 · D4 算法及 Transformer 集成筛选

2026-12-02 完成。十个方向均 STOP，0 GPU·h。固定池精确枚举 4,160 个候选池、232,960 个三元组。真实 CPU Pilot 执行 16 个策略臂、1,536 条请求和 1,200 个精确去重重构任务。冻结 C2+D4 在 12 个 Pilot 目标上已产出 36/36 个池内唯一有效槽。未筛结果也没有方向通过全部强对照。全集合真值 oracle 在更大的 P116 回放只剩 +0.61pp 唯一率余量。

| 交付 | 位置 |
| --- | --- |
| 十方向与最终论文裁决 | [综合报告](P140_All_10_Directions_Results.md) · [裁决](P140_GO_STOP_Decision.md) |
| 固定候选池、精确上限、逐 Seed 分层 | [静态报告](P135_Static_Selection_Oracle.md) · [分层 CSV](data/static_by_cohort_seed.csv) |
| 物理风险和历史独立评价 | [P136](P136_Physical_Data_Audit.md) · [P140](P140_Physical_Risk_Analysis.md) |
| 周期事件与条件 | [未筛结果](P138_Candidate_Pool_Results.md) · [D4 对照](P138_D4_Integration_Results.md) · [条件](P138_Condition_Response_Audit.md) |
| 偏好优化和集合信用 | [DPO](P139_Preference_Training_Results.md) · [RFT](P139_RL_Training_Results.md) |
| 完整统计和方法路径 | [注册表](P140_Algorithm_Comparison.csv) · [长表](P140_Paired_Metrics_Long.csv) |
| 资源、先验及身份 | [成本](P140_Compute_Cost_Summary.md) · [合同](Experiment_Protocol.md) · [历史校验](manifests/historical_SHA_verification.csv) |
| 原始样本和评价 | [组装收据](data/model_pilot/assembly_receipt.json) · [端点索引](data/model_pilot/evaluation/work/endpoint_records.json) · [全部臂指标](data/model_pilot/arm_metrics.csv) |

证据口径。机制测量和实际解码按证据级别分开。Pilot 使用一个冻结主干 Seed 与 P116 历史 Discovery 面板的 12 条目标。物理质量判断只见于 P117 的有限独立物理数据，当前不存在三 Seed 新 Final 或独立物理非劣确认。

旧失败输出保留在原日志及 `evaluation_startup_timeout`。影响本轮可复现路径的修复为导入路径消歧、事件状态正确接入与已编译 NequIP 权重显式路径。冻结结构、权重、属性口径和阈值照原合同。训练曲线、适配器权重、原始候选与评估全数归档。
