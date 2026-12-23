# D409 相关工作

核查日期 2026-12-02。

| 方向 | 文献 | 算法 | 对照 | 源码 |
| --- | --- | --- | --- | --- |
| D406、D409 | Cao、Qin、Liu、Tsai、Li，*Learning to Rank: From Pairwise Approach to Listwise Approach*，ICML 2007。[原文 DOI](https://doi.org/10.1145/1273496.1273513) | 以列表为实例，学习排列或 top-k 概率。 | 现有列表监督与集合标签属于同一大类。本轮显式集合状态参与生成，输出预算固定。 | 未核查 |
| D409 | Rafailov、Sharma、Mitchell、Manning、Ermon、Finn，*Direct Preference Optimization: Your Language Model is Secretly a Reward Model*，NeurIPS 2023，DOI 10.52202/075280-2338。[原文](https://proceedings.neurips.cc/paper_files/paper/2023/hash/a85b405ed65c6477a4fe8302b5e06ce7-Abstract-Conference.html) | 固定 reference，优化对数似然比差的 logistic 损失。 | 这里重用 DPO 损失。唯一针对当前任务的增量是根据固定质量域与 E3 边际构造条件翻转，配套集合向量和打乱集合对照。 | [DPO](https://github.com/eric-mitchell/direct-preference-optimization) |
| D409 | Lanchantin、Chen、Dhuliawala、Yu、Weston、Sukhbaatar、Kulikov，*Diverse Preference Optimization*，2025，arXiv:2501.18101。[原文及作者表](https://arxiv.org/abs/2501.18101) | 质量受控的多样性配对，目标是更广的有效输出。 | 用多样性改变 DPO 训练信号已有先例。 | 未核查 |
| D409 | Samuel、Chang、Iyyer，*Recovering Diversity Without Losing Alignment: A DPO Recipe for Post-Trained LLMs*，2026 预印本，arXiv:2605.30021。[原文及作者表](https://arxiv.org/abs/2605.30021) | 边际多样性配对、基础模型回复改写和质量约束。 | 对隐式上下文的多样性偏好最接近。这里另有已生成晶体的集合条件及周期图视图。 | [ReDiPO](https://github.com/vsamuel2003/ReDiPO) |
| D409、D410 | Andy Xu、Rohan Desai、Larry Wang、Ethan T. Ritz、Gabriel Hope，*PLaID++: A Preference Aligned Language Model for Targeted Inorganic Materials Design*，ICML 2026。[原文](https://proceedings.mlr.press/v306/xu26l.html) | 晶体 LLM 使用 Wyckoff 表示和材料后训练，对应稳定性、性质及多样性，报告坐标式表示下的坍缩风险。 | 作为直接晶体后训练先例，排除“首次对晶体模型做偏好优化”。本轮看同一候选对在集合上下文下的真值翻转。 | 代码身份未核查 |
| D409、D410 | Pawan Prakash 等，*Reinforcement Learning on the Discrete Composition Channel of a Crystal Generator: Validated Gains and Reward Hacking*，2026 预印本，arXiv:2610.03880。[原文](https://arxiv.org/abs/2610.03880) | OMatG 组成通道 GRPO，审计外部物理代理及奖励投机。 | 说明晶体生成 RL 和奖励投机已有直接先例。本轮只验证冻结 SLICES 序列的集合边际及离线适配。 | [OMatGRPO](https://github.com/paprakash/OMatGRPO) |
| D408–D410 | Junwu Chen、Jeff Guo、Edvin Fako、Philippe Schwaller，*Accelerating inverse materials design using generative diffusion models with reinforcement learning*（MatInvent），2025 预印本，arXiv:2511.03112。[原文及作者表](https://arxiv.org/abs/2511.03112) | MatterGen 的评价、奖励后训练、回放和多样性过滤。 | 生成模型、数据和奖励范围不同。序列化候选集合的精确信用仍需要证明独立系统收益。 | [MatInvent](https://github.com/schwallergroup/matinvent) |

[全量原创性核查](../P140_Literature_Novelty_Audit.md)
