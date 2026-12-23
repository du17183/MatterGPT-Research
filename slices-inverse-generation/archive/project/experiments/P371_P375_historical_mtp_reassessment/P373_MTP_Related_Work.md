# 相关工作与方法边界

公开来源核查日期 2026-12-09。任务适配不能直接继承其它语料的增益。

- **并行 MTP**训练共享骨干预测多个未来 token。不同工作可用独立分支、输出投影或不同损失比例。P45 共享映射和独立因果 Block 属于该家族。 [Gloeckle 等，ICML 2024](https://proceedings.mlr.press/v235/gloeckle24a.html)
- **顺序式 MTP**可用后一级读取先前表征加真实中间 token。和 P45 并行 head 的条件图不同。 [DeepSeek-V3 §2.2](https://arxiv.org/abs/2412.19437)
- **AdaMTP**在训练中按冻结参考熵差划分不同预测跨度。另有使用在线接受反馈控制推理草稿长度的 AMTP。P86 属于前者。 [AdaMTP](https://arxiv.org/abs/2608.00434) · [AMTP](https://arxiv.org/abs/2610.28619)
- **Speculative decoding**通过 draft、目标模型验证与拒绝补偿加速生成。**Medusa**用多个未来头构建候选树。**EAGLE**提供特征层草稿。**Lookahead/Jacobi**并行迭代固定点，不依赖训练辅助头。普通并行采样可以只并行独立请求，和 MTP 梯度目标无直接等价。 [Leviathan et al.](https://proceedings.mlr.press/v202/leviathan23a.html) · [Medusa](https://arxiv.org/abs/2401.10774) · [EAGLE](https://arxiv.org/abs/2401.15077) · [Lookahead](https://arxiv.org/abs/2402.02057)
- **结构概率与目标**。ASAp 讨论完整字符串在全局语法条件化下的分布。M01 研究冻结 C2 的局部合法转移所诱导的两步训练边缘，条件分布的含义不同。PCGrad 投影多任务冲突，P48 已测试相应问题，M01 的增量来自监督分布，非梯度投影。 [Grammar-Aligned Decoding](https://arxiv.org/abs/2405.21047) · [PCGrad](https://arxiv.org/abs/2001.06782)
- **注意力和滤波**。SATFormer 选择随上下文变化的早层 value。Mega 组合 EMA 与门控注意力，P86 的 MegaEMA 仅移植宽 16 过滤。 [SATFormer](https://arxiv.org/abs/2605.03953) · [Mega](https://arxiv.org/abs/2209.10655)
- **图生成和序列化**。GraphRNN 节点及边事件因子化、BPE 子词压缩、SLICES 周期图字串。它们给出不同的事件压缩参照。 [GraphRNN](https://proceedings.mlr.press/v80/you18a.html) · [BPE](https://aclanthology.org/P16-1162/) · [SLICES](https://doi.org/10.1038/s41467-023-42870-7)
- **任务内去重**。P47 调 H2 权重，P48 投影与固定权重，P55 相对于约束触发位置做归因，P88 分配角色或跨度，PFGP 预测图终态，P260 蒸馏筛后的候选。M01 直接重算多个合法中间分支的动态图转移，组件不同。其效应待实证。
