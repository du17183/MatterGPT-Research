# T01 连续属性反事实排序 的相关工作

| 方向 | 原论文与资料 | 监督、任务与机制 | 本地机制界限 |
| --- | --- | --- | --- |
| T01 | Bagal、Aggarwal、Vinod、Priyakumar，*MolGPT: Molecular Generation Using a Transformer-Decoder Model*，JCIM，2022。[DOI](https://doi.org/10.1021/acs.jcim.1c00600) · [官方实现](https://github.com/devalab/molgpt) | 分子 SMILES 自回归模型，拼接属性/骨架条件学习目标分子分布。 | 条件 MLE 和组合约束已存在；比较同一晶体在多查询值的 C2 后真实命中。 |
| T01 | Zha、Cao、Son、Yang、Katabi，*Rank-N-Contrast: Learning Continuous Representations for Regression*，NeurIPS 2023。[原文](https://arxiv.org/abs/2210.01189) · [作者代码](https://github.com/kaiwenzha/Rank-N-Contrast) | 按连续标签距离排序，约束不同样本的表示相似程度，目标为回归表征。 | 连续属性距离排序已有。T01 的操作数是一个固定 SLICES 在不同条件上的序列似然，端点评价是自由生成而非回归。 |
| T01 | Meng、Xia、Chen，*SimPO: Simple Preference Optimization with a Reference-Free Reward*，NeurIPS 2024。[原文](https://arxiv.org/abs/2405.14734) · [作者代码](https://github.com/princeton-nlp/SimPO) | 用长度归一的回答概率与常数间隔组织回答对偏好。 | T01 同一序列改查询，间隔依可认证物性距离。长度归一概率与 margin 本身有先例。 |
| T01/T03 | Wu 等，*AlphaDPO: Adaptive Reward Margin for Direct Preference Optimization*，ICML 2025。[原文](https://proceedings.mlr.press/v267/wu25af.html) | 给离线偏好对赋样本相关的奖励间隔，目标为指令对齐。 | 不把自适应间隔称为原创。T01 距离源于观测物性值，T03 拟合候选属性差的权重。代码版本未核查。 |
