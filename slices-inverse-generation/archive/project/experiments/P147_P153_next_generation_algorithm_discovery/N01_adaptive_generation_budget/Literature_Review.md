# 集合边际收益驱动的预算分配原始文献

核查时间 2026-12-02（中国标准时间）。作者实现页面与无法核实的代码单独标注。

- **Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters**，Charlie Snell, Jaehoon Lee, Kelvin Xu, Aviral Kumar，2024-08，ICLR 2025，arXiv:2408.03314。按题难度分配推理预算，过程验证器搜索/调整提议；数学推理。计算分配思想已有；本任务效用为有真实失败、重构和 E3 去重的 D4 集合，增量须超过同任务 Bandit。 [论文](https://arxiv.org/abs/2408.03314) · 官方代码未核实
- **Adaptive Test-Time Compute Allocation for Reasoning LLMs via Constrained Policy Optimization**，Zhiyuan Zhai, Bingcong Li, Bingnan Xiao, Ming Li, Xin Wang，2026-04，arXiv 预印本，arXiv:2604.14853。共享预算约束、停止决策及 Lagrangian oracle，MATH/GSM8K。与共享跨目标预算高度邻近，集合目标和重构成本需要实证独立收益。 [论文](https://arxiv.org/abs/2604.14853) · 官方代码未核实
