# I12 原论文与代码

- [PICARD](https://aclanthology.org/2021.emnlp-main.779/)。增量语法解析与约束解码。源实验验证阶段在推理。 作者代码入口 https://github.com/ServiceNow/picard 已核查。 访问日期 2026-12-06。
- [Grammar-Constrained Decoding](https://aclanthology.org/2023.emnlp-main.674/)。输入依赖语法与结构化输出，无需微调的强先例。 代码 未核实。 访问日期 2026-12-06。
- [Better & Faster LLMs via Multi-token Prediction](https://arxiv.org/abs/2404.19737)。共享骨干并行训练辅助预测头，适用容量匹配。 代码 未核实。 访问日期 2026-12-06。

与 PRA/NIAM 只作用于端点引用不同。与 P33 草稿阶段特征不同，此处状态进入同一生成主头训练。

历史裁决。**GO，限 NIAM 节点身份预测机制。** 在三份冻结 PRA-MLE 主干和 200 个独立测试结构上，NIAM 相比 B0 的裸指针 Top‑1 改善 **+0.5465 pp**，Seed 95% CI **[+0.4612,+0.6318]**。相对同参数控制为 **+0.2140 pp**，区间 **[+0.1133,+0.3148]**。节点 NLL 相对同参数对照降低 **0.0030 nats**，三个 Seed 同向。原 Gate 读出的 Top‑1 相对 B0 只提高 **+0.0021 pp**，区间 **[−0.0069,+0.0110]**。此处 GO 是可申请下一轮验证的机制信号。 〔@PROJECT_ROOT@/experiments/P100_node_identity_reference_query/reports/P100_final_decision.md:3〕

有界查新用于确认直接近邻。不能据此声称领域首次。
