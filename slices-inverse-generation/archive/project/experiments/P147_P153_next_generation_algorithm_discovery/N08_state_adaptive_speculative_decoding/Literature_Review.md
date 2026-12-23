# C2 状态感知推测解码原始文献

核查时间 2026-12-02（中国标准时间）。作者实现页面与无法核实的代码单独标注。

- **Fast Inference from Transformers via Speculative Decoding**，Yaniv Leviathan, Matan Kalman, Yossi Matias，2023，ICML，PMLR v202。接受率 p/q 和正残差保持目标分布。通用精确性属于先例，周期支持回滚为适配。 [论文](https://proceedings.mlr.press/v202/leviathan23a.html) · 官方代码未核实
- **Grammar-as-a-Drafter: More Tokens per Speculative Decoding Step on Grammar-Constrained Structured Outputs**，John Zhang, Silky Arora，2026-11，arXiv 预印本，arXiv:2611.28349。利用语法强制路径作为结构输出草稿，部分方案不保持原词元分布。强制输入机制已有相近工作，需区分完全概率保持与只保输出结构。 [论文](https://arxiv.org/abs/2611.28349) · 官方代码未核实
- **FactorSpec: Serving Exact Relational Constraints as Speculative Drafts**，Jianchang Su, Dawei Xiang, Wei Zhang，2026-11，arXiv 预印本，arXiv:2611.02297。将精确关系约束作为服务器草稿，与 N-gram/跳转比较。动态合法关系感知草稿已经存在，不能把遮罩创新等同系统吞吐。 [论文](https://arxiv.org/abs/2611.02297) · 官方代码未核实
