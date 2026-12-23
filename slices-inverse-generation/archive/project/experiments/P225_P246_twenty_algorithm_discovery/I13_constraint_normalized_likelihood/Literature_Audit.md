# I13 原论文与代码

- [PICARD](https://aclanthology.org/2021.emnlp-main.779/)。增量语法解析与约束解码。源实验验证阶段在推理。 作者代码入口 https://github.com/ServiceNow/picard 已核查。 访问日期 2026-12-06。
- [Grammar-Aligned Decoding](https://arxiv.org/abs/2405.21047)。局部 mask 重新归一与完整合法序列的全局条件分布不同。 代码 未核实。 访问日期 2026-12-06。
- [Grammar-Constrained Decoding](https://aclanthology.org/2023.emnlp-main.674/)。输入依赖语法与结构化输出，无需微调的强先例。 代码 未核实。 访问日期 2026-12-06。

MLE+软合法质量或仅端点损失见 P19/P99。新路线直接把冻结全位置 C2 合法集合用于续训归一化。

历史裁决。**STOP。冻结主干 CPU 结果未证明动态合法集合损失优于普通端点加权。** 〔@PROJECT_ROOT@/experiments/P19_legal_endpoint_loss/reports/P19_decision.md:3〕

有界查新用于确认直接近邻。不能据此声称领域首次。
