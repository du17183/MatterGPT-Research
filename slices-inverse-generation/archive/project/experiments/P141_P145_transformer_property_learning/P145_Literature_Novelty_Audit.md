# P145 · 文献与算法撞车核查

核查日期 2026-12-02。只采用原文、出版页及作者仓库。每条说明可借用的已知机制与本次待检验的增量。公开代码未获认证时标未核查。

| 方向 | 原论文与资料 | 监督、任务与机制 | 本地机制界限 |
| --- | --- | --- | --- |
| T01 | Bagal、Aggarwal、Vinod、Priyakumar，*MolGPT: Molecular Generation Using a Transformer-Decoder Model*，JCIM，2022。[DOI](https://doi.org/10.1021/acs.jcim.1c00600) · [官方实现](https://github.com/devalab/molgpt) | 分子 SMILES 自回归模型，拼接属性/骨架条件学习目标分子分布。 | 条件 MLE 和组合约束已存在；比较同一晶体在多查询值的 C2 后真实命中。 |
| T01 | Zha、Cao、Son、Yang、Katabi，*Rank-N-Contrast: Learning Continuous Representations for Regression*，NeurIPS 2023。[原文](https://arxiv.org/abs/2210.01189) · [作者代码](https://github.com/kaiwenzha/Rank-N-Contrast) | 按连续标签距离排序，约束不同样本的表示相似程度，目标为回归表征。 | 连续属性距离排序已有。T01 的操作数是一个固定 SLICES 在不同条件上的序列似然，端点评价是自由生成而非回归。 |
| T01 | Meng、Xia、Chen，*SimPO: Simple Preference Optimization with a Reference-Free Reward*，NeurIPS 2024。[原文](https://arxiv.org/abs/2405.14734) · [作者代码](https://github.com/princeton-nlp/SimPO) | 用长度归一的回答概率与常数间隔组织回答对偏好。 | T01 同一序列改查询，间隔依可认证物性距离。长度归一概率与 margin 本身有先例。 |
| T01/T03 | Wu 等，*AlphaDPO: Adaptive Reward Margin for Direct Preference Optimization*，ICML 2025。[原文](https://proceedings.mlr.press/v267/wu25af.html) | 给离线偏好对赋样本相关的奖励间隔，目标为指令对齐。 | 不把自适应间隔称为原创。T01 距离源于观测物性值，T03 拟合候选属性差的权重。代码版本未核查。 |
| T02 | Gloeckle、Youbi Idrissi、Rozière、Lopez-Paz、Synnaeve，*Better & Faster Large Language Models via Multi-token Prediction*，ICML 2024。[原文](https://proceedings.mlr.press/v235/gloeckle24a.html) | 共享主干，多个未来位置平行头，从 token 序列中组合多步 CE。 | T02 的固定距离 K2 作为对照；新的监督字段是下一条完整周期边。此处部署仍单步 C2。论文准确源码版本未核查。 |
| T02 | You、Ying、Ren、Hamilton、Leskovec，*GraphRNN: Generating Realistic Graphs with Deep Auto-regressive Models*，ICML 2018。[原文](https://proceedings.mlr.press/v80/you18a.html) · [作者实现](https://github.com/JiaxuanYou/graph-generation) | 自回归单独分解节点生成和边生成，学习无向图分布。 | 周期边有整数镜像，作用作为训练辅助监督且不改 SLICES 主生成单元。 |
| T02 | Chen、Wang、He、Du、Hassoun、Xu、Liu，*Graph Generative Pre-trained Transformer*，ICML 2025。[原文](https://proceedings.mlr.press/v267/chen25bl.html) | 用节点集合/边集合序列化、训练接口学习通用图生成。 | 结构级监督和编码已有，T02 保留冻结序列并按 C2 语义对齐下一整边，实效必须胜过同三字段对照。官方代码版本未核查。 |
| T02 | Mahajan、Goyal、Youbi Idrissi、Pezeshki、Mitliagkas、Lopez-Paz、Ahuja，*Beyond Multi-Token Prediction: Pretraining LLMs with Future Summaries*，ICLR 2026。[原文](https://arxiv.org/abs/2510.14751) · [会议](https://proceedings.iclr.cc/paper_files/paper/2026/hash/693d7541bd31cca2dcb780abfd8d204c-Abstract-Conference.html) | 预测前缀之后的词袋摘要或逆向模型学得的摘要，作为辅助监督。 | 未来结构摘要作为辅助监督已有先例。T02 只预测已定义的确定周期边字段，输入不读取任意未来，价值需配对系统效果。官方代码未核查。 |
| T02 | Frydenlund、Wong、Lambert、Rudzicz，*Multi-Token Prediction and Alternative Tokenization Improve Learning Latent Multi-Hop Graph Search at Scale*，2026 预印本。[原文](https://arxiv.org/abs/2610.31439) | 在合成多跳图搜索上同时研究 MTP、tokenization 和训练数据结构。 | 图任务上 MTP 已存在。T02 自变量是对齐周期边语义；不能把其结果直接外推到图搜索或反之。官方代码未核查。 |
| T03 | Rafailov 等，*Direct Preference Optimization: Your Language Model is Secretly a Reward Model*，NeurIPS 2023。[原文](https://proceedings.neurips.cc/paper_files/paper/2023/hash/a85b405ed65c6477a4fe8302b5e06ce7-Abstract-Conference.html) · [作者实现](https://github.com/eric-mitchell/direct-preference-optimization) | 固定 reference，对偏好序列概率差优化 logistic；训练不要求在线 rollout。 | T03 用完全相同候选对、对称约束支持和连续属性加权，普通 DPO 本身是强基线。 |
| T03 | Zhou、Agrawal、Zhang、Indurthi、Zhao、Song、Xu、Zhu，*WPO*，EMNLP 2024。[原文](https://aclanthology.org/2024.emnlp-main.475/) · [作者实现](https://github.com/wzhouad/WPO) | 依当前策略概率加权历史偏好，使 off-policy 数据接近当前策略。 | 加权 DPO 先例明确。T03 权重来自物性误差，而非重要性修正；不能声称在线或校准置信度。 |
| T03 | Dong 等，*RAFT: Reward rAnked FineTuning for Generative Foundation Model Alignment*，2023 预印本。[原文](https://arxiv.org/abs/2304.06767) | 用评分高的已生成样本继续监督拟合，奖励排名用于样本选择。 | 本轮高质量 SFT 与 reward-weighted SFT 是直接对照，不能将候选筛选收益归因于偏好比率。源码身份未核查。 |
| T03 | Zhou 等，*Beyond One-Preference-Fits-All Alignment: Multi-Objective Direct Preference Optimization*，Findings ACL 2024。[原文](https://aclanthology.org/2024.findings-acl.630/) · [作者实现](https://github.com/ZHZisZZ/modpo) | 多目标特定权重的语言对齐，使用多个反馈维度。 | 多目标偏好已有。T03 明确排除训练中的代理冲突，科学范围是固定公差的二维物性。 |
| T03 | Xu、Desai、Wang、Ritz、Hope，*PLaID++: A Preference Aligned Language Model for Targeted Inorganic Materials Design*，ICML 2026。[原文](https://proceedings.mlr.press/v306/xu26l.html) · [作者实现](https://github.com/andaero/PLaID) | 晶体语言模型偏好后训练，依 Wyckoff 文本和可验证晶体属性目标。报告坐标表征下的分布坍塌风险。 | 直接的晶体语言偏好先例。T03 能主张的机制仅为具体 C2 支持与双属性连续误差消融。 |

历史代码重叠见各方向的查重表。三条线复用了成熟损失和标准深度学习结构。只有相对公平的强基线得到可归因、可复现的系统收益，才可提出针对周期序列的算法增量。
