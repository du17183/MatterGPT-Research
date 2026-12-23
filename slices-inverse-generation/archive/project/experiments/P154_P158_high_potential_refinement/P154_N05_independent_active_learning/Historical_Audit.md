# N05 原始结果和数据身份

已直接核查 [P153 获取函数](../../P147_P153_next_generation_algorithm_discovery/src/value_data153.py) 与 [原始配对效应](../../P147_P153_next_generation_algorithm_discovery/N05_identifiability_active_learning/paired_label_efficiency.csv)。以训练池未见候选的图特征差分预测归一化属性差。对形成能差除以 0.35 eV/atom，对带隙差除以 0.5 eV；绝对误差先在组成内遍历两属性及所有差分，再跨组成与三条采样带汇总。原始 A2 在 Validation 选出，170 个 Calibration 组成上 +8.60% [5.01%,12.64%]。总 96 槽含 64 个共有初始标签、32 个逐步获取标签。额外共享锚点成本另计，候选的真实标签仅在获取之后反馈。A7 明确允许提前读取标签，仅供诊断。

新清点核对 MatterGPT 和 SLICES 两份发布副本，三份 SHA 逐一相同。已认证 A 的源行全部来自发布 train。A 内再筛剩余组成无法生成新的可用 N05 组；第一次候补筛查断言发现不同 CIF 的同组条目，进一步检查图特征和发布分区后确认它们无法提供新的可判别差分。原始发布 val/test 本身在先前 N05 没有使用，按单独前置合同重新认证。P116 的历史覆盖账本及构造源码证明其 B 候选剔除了整套 MP-20 三分区的已知组成，P145 Final 仅从 B 选，额外与整个 B 的 771 个合格组成直接核对。没有读 Final 的内容或建立成员枚举。
