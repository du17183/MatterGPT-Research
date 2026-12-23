# P200 源码和输入审计

【已直接核查】P197 的 MatterGPT 组成由 v4.0.2 的原生双支路自回归模型从 BOS 产生，条件为两维属性与所有训练/采样固定的未知晶系向量。词表 183，块长 415。C2 先给元素 Token 分配合法支持，进入整数端点时结束元素前缀，解析过的动态覆盖和 EOS 条件沿用原状态机。周期边 Token 的发出与组成 Token 同属一次原生自回归进程。P197 原始日志保存了各请求完整输出和原子前缀，组成概率向量在本轮重新从冻结调用获得。

- [冻结 MatterGPT 的训练与采样](../../P195_P199_property_conditioned_diffusion/src/ar.py) 中的 `build`、`train` 和 `generate`。
- [动态合法支持和状态推进](../../P30_constrained_curriculum/src/mask30.py) 中的 `Masks.allowed_ids` 和 `Prefix.append`。
- [P197 自由组成入口](../../P195_P199_property_conditioned_diffusion/src/generation.py) 的 `Engine.pool(..., task="B")`。

【已直接核查】P197 D3 的组成模型实际是一个 110,007 参数的条件 GRU，元素用整数 ID 表示，每原子发出一次元素 Token，EOS 或 20 原子上限结束。模型训练仅给形成能、带隙，未训练全属性空分支。独立的 D1 图模型接收生成的有序原子列表、两属性及 16 个离散降噪阶段。P197 的 D3 增量不能被称为 Transformer 方法。

- [D3 的组成和条件图源码](../../P195_P199_property_conditioned_diffusion/src/conditional.py) 中的 `Composition`、`ConditionedPair` 与 `generate`。
- [检查点选择](../../P195_P199_property_conditioned_diffusion/data/generation_checkpoint_lock.json)。AR@3000、组成 GRU@6000、D1@12000，用原 SHA 严格加载。
- [消费的历史文件 SHA](../data/frozen_parent.json) 与完整父实验 SHA256SUMS 核对。P197 原 16 目标请求的端点和 SHA 完整保留。P196 两臂相同父初值，D1 图模型有历史 C1 暖启动，AR 从随机初值同条件复训。此历史不应归因给任一新增反馈机制。

【已直接核查】P96 几何、NequIP 模型、结构去重及两个属性代理均通过上轮冻结入口。D2/D4 选择使用 P0 形成能代理，判定用 ALIGNN 的形成能和带隙。正式图权重、历史报告及 P146 Final 继续冻结。 [评价包装](../src/eval200.py)
