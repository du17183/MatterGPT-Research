# P256 · I13 冻结复算

原始训练继承 P195 双属性 v4.0.2 AR step3000、183 词、415 上下文。两个属性采用冻结 Train 的逐轴 Z 标准化，晶系通道为零。B3 是完整词表的有效 Token CE。I13 对相同 C2 状态和合法支持做条件 CE。128 次更新、136,362 个监督 Token、训练 Seed 22501。冻结权重和逐样本文件的 SHA 与锁相符。本轮通过读取历史已保存的权重和端点复算，没有重跑 P246 生成。

12 开发目标，用 B3 和 I13 的相同 8 个采样请求分母重算，合理唯一 +3/96 即 +3.125 pp。形成能命中净少 10/96，带隙净多 3/96。样本属单个训练 Seed，不能据此判定独立性能。96 条开发结构上另逐 Token 按真前缀重放两个模型与原始 REF，12,332 个位置/模型。所有位置原生目标落在冻结 C2 允许集合。

[原计划及冻结步](../../P225_P246_twenty_algorithm_discovery/P225_shared_audit/training_schedule.json) · [原损失实现](../../P225_P246_twenty_algorithm_discovery/src/campaign.py) · [逐目标复算](../P256_i13_failure_attribution/P256_I13_Target_Effects.csv) · [模型哈希](../P256_i13_failure_attribution/attribution_receipt.json)
