# D408 相关工作

核查日期 2026-12-02。

| 方向 | 文献 | 算法 | 对照 | 源码 |
| --- | --- | --- | --- | --- |
| D405、D408 | Chen、Kornblith、Norouzi、Hinton，*A Simple Framework for Contrastive Learning of Visual Representations*，ICML 2020。[原文](https://proceedings.mlr.press/v119/chen20j.html) | 用增强构造同源正对，NT-Xent 对比损失在表征空间压近同源视图。 | D408 拟议交叉匹配用同组成、同晶系的物性标签定义错误条件。随机负条件不满足数据合同。 | [SimCLR](https://github.com/google-research/simclr) |
| D405、D407、D408 | Xiao 等，*An invertible crystal representation for high-throughput generative modeling of materials*，Nature Communications 2023。[原文 DOI](https://www.nature.com/articles/s41467-023-42870-7) | 周期结构串、反演及结构生成。 | SLICES 图表示、周期边和重构属于已有技术。本轮的机制结论限定于遗留 MatterGPT 权重与冻结语法。 | [SLICES 版本历史](https://github.com/xiaohang007/SLICES/releases) |
| D408–D410 | Junwu Chen、Jeff Guo、Edvin Fako、Philippe Schwaller，*Accelerating inverse materials design using generative diffusion models with reinforcement learning*（MatInvent），2025 预印本，arXiv:2511.03112。[原文及作者表](https://arxiv.org/abs/2511.03112) | MatterGen 的评价、奖励后训练、回放和多样性过滤。 | 生成模型、数据和奖励范围不同。序列化候选集合的精确信用仍需要证明独立系统收益。 | [MatInvent](https://github.com/schwallergroup/matinvent) |

[全量原创性核查](../P140_Literature_Novelty_Audit.md)
