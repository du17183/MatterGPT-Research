# B08 计算机制

以最近一次全梯度输出的投影梯度 ∞ 范数为可观察状态，低于 0.01 后改用 B07 部分复算，否则用组尺度步长。固定从第 16 个 FG 开始的相同预算模板作为参照。原收敛容差保持。

证据入口 `P424_B08_progressive_accuracy`。参照：[P416 统一文献和来源](../P416_research_registry/P416_Literature_Audit.md)。
