# D406 相关工作

核查日期 2026-12-02。

| 方向 | 文献 | 算法 | 对照 | 源码 |
| --- | --- | --- | --- | --- |
| D406 | Zaheer 等，*Deep Sets*，NeurIPS 2017。[原文](https://papers.neurips.cc/paper/6931-deep-sets.pdf) | 元素逐点编码与交换不变聚合，用集合标签监督。 | 点式与均值聚合是 D406 架构对照。 | 本文原始源码未核查 |
| D406 | Lee、Lee、Kim、Kosiorek、Choi、Teh，*Set Transformer*，ICML 2019。[原文](https://proceedings.mlr.press/v97/lee19d.html) | 集合元素注意力和不变池化，直接建模相互依赖，诱导点使典型注意力复杂度下降。 | 跨候选注意力已经存在。本轮只有潜在结构冗余和质量共同监督的任务增量，未经训练结果验证。 | [Set Transformer](https://github.com/juho-lee/set_transformer) |
| D406、D409 | Cao、Qin、Liu、Tsai、Li，*Learning to Rank: From Pairwise Approach to Listwise Approach*，ICML 2007。[原文 DOI](https://doi.org/10.1145/1273496.1273513) | 以列表为实例，学习排列或 top-k 概率。 | 现有列表监督与集合标签属于同一大类。本轮显式集合状态参与生成，输出预算固定。 | 未核查 |

[全量原创性核查](../P140_Literature_Novelty_Audit.md)
