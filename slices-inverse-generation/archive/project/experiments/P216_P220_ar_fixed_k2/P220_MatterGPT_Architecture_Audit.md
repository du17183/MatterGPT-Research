# MatterGPT 条件和缓存接口

【已直接核查】选用 P195 双属性冻结 AR step3000，SHA256 `11b05527f4438ef111a6754b725e60a7fab49f664ee66de55364b838281aab2f`。模型由原版 SLICES v4.0.2 MatterGPT 实例化，183 词、415 词窗、96 维、双流各一层、4 头，318720 参数，训练时输入形成能、带隙及零晶系向量。P115 生产 B2 配置采用晶系与形成能，带隙在该配置中为评价目标。该阶段使用 P195 以让两个属性都实际进入模型。同阶段全部对照均持有同一冻结 checkpoint。见 [双属性训练配置](../P195_P199_property_conditioned_diffusion/data/training/AR/config.json) · [P115 锁](../P115_c2_d4_integrated_validation/manifests/experiment_lock.json)。

``text
tokens + learned position + token type
  property stream: linear(two standardized targets) prepended to tokens → causal blocks
  symmetry stream: linear(zero 7-vector) prepended to tokens → causal blocks
  concatenate streams → linear fusion → layer norm → 183-way LM head
``

属性条件由共享线性层映射两标量，在属性流中作为位置 0 嵌入，使用类型 0。晶系流使用类型 2。BOS 后的 SLICES Token 使用类型 1 和学习位置编码。两个条件嵌入都由模型在输入张量中构造，Tokenizer 的 Token ID 保持不变。属性流 Token 的层状态具有因果依赖；其条件槽 K/V 必须随属性变化。在多层架构中这种差异还能传到早期层之后的 Token 槽。当前缓存适配统一在变条件时重算两个流，因而不会错用旧属性的条件槽或缓存。见 [MatterGPT.forward](../../repositories/SLICES-v4.0.2/MatterGPT/1_train_generate/model.py#L268) · [SlotKV](../P107_c2_aware_active_row_scheduling/src/kv_cache_compaction.py#L24)。

原作者模型 forward 用全前缀。P107 的 SlotKV 分配按 stream、层和请求槽拥有的 K/V 张量，条件索引 0，BOS 索引 1，请求位置 pos 对应 cache pos+1。保留的 C0 快照包括最后预测 logits，以及已初始化的 K/V 前缀。相同条件下只复制有效切片，分支拥有独立槽。条件变化时用新条件与同 Token 前缀依次预填，之后重用本分支缓存。物理前向和使用过的 Token 行分别计数。

C2 的 `Prefix` 跟踪语法、已声明节点、覆盖位图、实际边、重复边、端点与掩码区间。分支复制各可变集合，保持冻结 grammar 和词表。本次保留每请求独立 Masks 缓存。启动新前缀也检查同一合法掩码。EOS 在完整边事件处且所有节点已覆盖时允许，保证闭合所需的最少 Token 为每覆盖两个节点约三 Token，精确规则以冻结 Masks 为准。Native graph 与 P96 合理 CIF 是后续独立的门。见 [冻结 C2](../P30_constrained_curriculum/src/mask30.py) · [原始语法状态](../../p15_20261122/src/constraints.py#L60)。

【已直接核查】真实权重 CPU 单个参考序列 142 个采样决定逐 Token 与原生 dense forward 一致，最大掩码概率误差 9.54×10⁻⁷，断点全词表 logits 最大绝对误差 2.38×10⁻⁶。复用同条件缓存结果逐项一致；变条件重新预填与相同条件、相同 Token 前缀的完整新预填结果逐项一致。用变条件 dense logits 与旧缓存 logits 对照的最大偏差约 0.261。测试规模只支持接口正确性。见 [测试](P220_KV_Cache_Correctness.csv)。
