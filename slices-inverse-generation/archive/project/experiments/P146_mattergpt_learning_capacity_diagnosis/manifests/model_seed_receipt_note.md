# 模型训练身份与请求 RNG

F 的 CURRENT 使用冻结 P116 seed 9301 单形成能条件模型，由 GPU receipt weight SHA 与 P116 lock 一致性证明。CURRENT receipt 的 native_initial_seed 字段由传入的占位字典继承为 42，不能用来识别实际权重，保留原 receipt 并以本说明及 source lock 纠正。T0 的实例化权重实际是 native seed 42。C_MLE、C_LONG 与各 T01 臂实际由 native seed 42 初始化，更新 Seed 14142。

生成原始记录 training_seed=14142 是共享调度批标签。真实生成随机流使用各 request_id 的确定性哈希与公共阶段 sampling_seed。比较中通过 request_id 与实际 tape SHA 验证完全配对。扩大每臂请求数量不增加独立训练 Seed。
