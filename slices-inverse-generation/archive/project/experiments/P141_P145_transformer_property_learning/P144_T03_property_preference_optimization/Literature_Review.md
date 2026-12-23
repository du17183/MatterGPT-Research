# T03 属性误差偏好 的相关工作

| 方向 | 原论文与资料 | 监督、任务与机制 | 本地机制界限 |
| --- | --- | --- | --- |
| T01/T03 | Wu 等，*AlphaDPO: Adaptive Reward Margin for Direct Preference Optimization*，ICML 2025。[原文](https://proceedings.mlr.press/v267/wu25af.html) | 给离线偏好对赋样本相关的奖励间隔，目标为指令对齐。 | 不把自适应间隔称为原创。T01 距离源于观测物性值，T03 拟合候选属性差的权重。代码版本未核查。 |
| T03 | Rafailov 等，*Direct Preference Optimization: Your Language Model is Secretly a Reward Model*，NeurIPS 2023。[原文](https://proceedings.neurips.cc/paper_files/paper/2023/hash/a85b405ed65c6477a4fe8302b5e06ce7-Abstract-Conference.html) · [作者实现](https://github.com/eric-mitchell/direct-preference-optimization) | 固定 reference，对偏好序列概率差优化 logistic；训练不要求在线 rollout。 | T03 用完全相同候选对、对称约束支持和连续属性加权，普通 DPO 本身是强基线。 |
| T03 | Zhou、Agrawal、Zhang、Indurthi、Zhao、Song、Xu、Zhu，*WPO*，EMNLP 2024。[原文](https://aclanthology.org/2024.emnlp-main.475/) · [作者实现](https://github.com/wzhouad/WPO) | 依当前策略概率加权历史偏好，使 off-policy 数据接近当前策略。 | 加权 DPO 先例明确。T03 权重来自物性误差，而非重要性修正；不能声称在线或校准置信度。 |
| T03 | Dong 等，*RAFT: Reward rAnked FineTuning for Generative Foundation Model Alignment*，2023 预印本。[原文](https://arxiv.org/abs/2304.06767) | 用评分高的已生成样本继续监督拟合，奖励排名用于样本选择。 | 本轮高质量 SFT 与 reward-weighted SFT 是直接对照，不能将候选筛选收益归因于偏好比率。源码身份未核查。 |
| T03 | Zhou 等，*Beyond One-Preference-Fits-All Alignment: Multi-Objective Direct Preference Optimization*，Findings ACL 2024。[原文](https://aclanthology.org/2024.findings-acl.630/) · [作者实现](https://github.com/ZHZisZZ/modpo) | 多目标特定权重的语言对齐，使用多个反馈维度。 | 多目标偏好已有。T03 明确排除训练中的代理冲突，科学范围是固定公差的二维物性。 |
| T03 | Xu、Desai、Wang、Ritz、Hope，*PLaID++: A Preference Aligned Language Model for Targeted Inorganic Materials Design*，ICML 2026。[原文](https://proceedings.mlr.press/v306/xu26l.html) · [作者实现](https://github.com/andaero/PLaID) | 晶体语言模型偏好后训练，依 Wyckoff 文本和可验证晶体属性目标。报告坐标表征下的分布坍塌风险。 | 直接的晶体语言偏好先例。T03 能主张的机制仅为具体 C2 支持与双属性连续误差消融。 |
