# P247–P250 结论

**STOP，停在 P247。** I16 两臂旧模型和训练曲线逐位复现。新审计完成 1,152 个真实结构、4,608 个合法前缀、384 个互异开发组成的配对预测。I16 已经做过单前缀到完整周期图的辅助学习。从真实前缀提取周期边数有信号，Transformer 隐状态对强对照未建立净收益。

| 开发基线 | P4 对独立周期边预测的 MAE 改善 |
| --- | --- |
| 只用组成 P0 | +12.94% |
| 显式部分图与置乱隐藏状态 P5 | +6.94% |
| 同样的组成、属性、Token 统计和显式部分图 P6 | +2.06%，绝对改善 0.1594 条，95% CI [−0.0674,+0.3904]，Holm p=0.2611 |

预注册要求同时超过 P5 与 P6。三个主标签均未过门。因此没有新 PFGP 训练、生成、独立确认或额外 GPU 调用。GPU 用量 0 GPU·h。没有新证据将该方法定为第二创新点。保留原 I16 不同索引的科学披露和新测试首次失败日志。

- [P247 完整裁决](../P247_i16_reproduction_and_prefix_audit/P247_GO_STOP_Decision.md)
- [冻结 I16 重演](P250_I16_Reproduction.md) · [不变量定义](P250_Invariant_Definitions.md) · [前缀清单](../P247_i16_reproduction_and_prefix_audit/P247_Prefix_Dataset_Manifest.csv)
- [实际预测对照](../P247_i16_reproduction_and_prefix_audit/P247_Composition_Control_Results.csv) · [原论文](P250_Literature_Novelty_Audit.md)
- [P250 裁决](P250_GO_STOP_Decision.md) · [计算开销](P250_Compute_Cost_Summary.md) · [SHA256SUMS](SHA256SUMS)
- [预注册](../prereg.md) SHA256 46731047e554246c634dc0c3b5a00ad7ca2ca273e19e571f86b0d315e85d9cd3
