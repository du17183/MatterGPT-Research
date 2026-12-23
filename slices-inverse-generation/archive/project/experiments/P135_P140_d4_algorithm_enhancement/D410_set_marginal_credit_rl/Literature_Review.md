# D410 相关工作

核查日期 2026-12-02。

| 方向 | 文献 | 算法 | 对照 | 源码 |
| --- | --- | --- | --- | --- |
| D409、D410 | Andy Xu、Rohan Desai、Larry Wang、Ethan T. Ritz、Gabriel Hope，*PLaID++: A Preference Aligned Language Model for Targeted Inorganic Materials Design*，ICML 2026。[原文](https://proceedings.mlr.press/v306/xu26l.html) | 晶体 LLM 使用 Wyckoff 表示和材料后训练，对应稳定性、性质及多样性，报告坐标式表示下的坍缩风险。 | 作为直接晶体后训练先例，排除“首次对晶体模型做偏好优化”。本轮看同一候选对在集合上下文下的真值翻转。 | 代码身份未核查 |
| D410 | Shapley，*A Value for n-Person Games*，Princeton 1953。[原文 DOI](https://doi.org/10.1515/9781400881970-018) | 合作博弈，按所有加入顺序平均玩家边际效用。 | 本轮 K=8 精确 Shapley 是参考诊断，策略梯度及材料效果仍需各自验证。 | 数学定义 |
| D410 | Wolpert、Tumer，*Optimal Payoff Functions for Members of Collectives*，2001。[原文](https://www.eecs.harvard.edu/cs286r/courses/spring06/papers/wolptumer_optimalPay01.pdf) | 将集体回报与移除成员影响后的反事实回报作差。 | LOO 价值差是 difference reward 类机制的已知实例。 | 未核查 |
| D410 | Foerster 等，*Counterfactual Multi-Agent Policy Gradients*，AAAI 2018，arXiv:1705.08926。[原文](https://arxiv.org/abs/1705.08926) | 集中式 critic 对某 agent 的动作边缘化，同时固定其他 agent 动作。 | COMA 提供信用分配先例。本轮枚举有限集合，用删除候选基线，无 critic。 | 论文源码版本未核查 |
| D410 | Ahmadian 等，*Back to Basics: Revisiting REINFORCE-Style Optimization for Learning from Human Feedback in LLMs*，ACL 2024。[原文](https://aclanthology.org/2024.acl-long.662/) | 当前策略采样，用同提示其他完成的平均个人回报作控制变量。 | RLOO 的个人奖励基线与删除材料后重新优化 R=3 集合的值函数有区别，但都属于 leave-one-out 信用类先例。 | [作者实现说明](https://huggingface.co/blog/putting_rl_back_in_rlhf_with_rloo) |
| D410 | Shao 等，*DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models*，2024，arXiv:2402.03300。[原文](https://arxiv.org/abs/2402.03300) | GRPO 按组归一化各答案奖励，带 reference KL。 | 历史离线样本的 reward-weighted NLL 没有 on-policy GRPO 的行为概率或 ratio。 | [DeepSeekMath](https://github.com/deepseek-ai/DeepSeek-Math) |
| D410 | Mouret、Clune，*Illuminating Search Spaces by Mapping Elites*，2015，arXiv:1504.04909。[原文](https://arxiv.org/abs/1504.04909) | 描述符分格，在每格保留更高适应度解。 | 系统层质量多样性搜索已有，D402 与 D410 没有把 archive beam 重新命名。 | 本文原始源码未核查 |
| D409、D410 | Pawan Prakash 等，*Reinforcement Learning on the Discrete Composition Channel of a Crystal Generator: Validated Gains and Reward Hacking*，2026 预印本，arXiv:2610.03880。[原文](https://arxiv.org/abs/2610.03880) | OMatG 组成通道 GRPO，审计外部物理代理及奖励投机。 | 说明晶体生成 RL 和奖励投机已有直接先例。本轮只验证冻结 SLICES 序列的集合边际及离线适配。 | [OMatGRPO](https://github.com/paprakash/OMatGRPO) |
| D408–D410 | Junwu Chen、Jeff Guo、Edvin Fako、Philippe Schwaller，*Accelerating inverse materials design using generative diffusion models with reinforcement learning*（MatInvent），2025 预印本，arXiv:2511.03112。[原文及作者表](https://arxiv.org/abs/2511.03112) | MatterGen 的评价、奖励后训练、回放和多样性过滤。 | 生成模型、数据和奖励范围不同。序列化候选集合的精确信用仍需要证明独立系统收益。 | [MatInvent](https://github.com/schwallergroup/matinvent) |

[全量原创性核查](../P140_Literature_Novelty_Audit.md)
