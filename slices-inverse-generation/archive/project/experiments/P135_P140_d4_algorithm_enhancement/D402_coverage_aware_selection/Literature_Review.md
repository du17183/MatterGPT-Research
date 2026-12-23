# D402 相关工作

核查日期 2026-12-02。

| 方向 | 文献 | 算法 | 对照 | 源码 |
| --- | --- | --- | --- | --- |
| D401、D402 | Porumbel、Hao、Glover，*A simple and effective algorithm for the MaxMin diversity problem*，Annals of Operations Research，2011。[原文与 DOI 10.1007/s10479-011-0898-z](https://cedric.cnam.fr/~porumbed/papers/paperAOR11.pdf) | 输入距离矩阵和集合大小，最大化最小成对距离。MaxSum 使用成对距离之和。 | MaxMin、MaxSum、枚举均属成熟组合优化。D401 的变动是池内 P0 误差 MAD 限额。 | 未核查 |
| D402 | Kulesza、Taskar，*Determinantal Point Processes for Machine Learning*，Foundations and Trends in Machine Learning，2012，arXiv:1207.6083。[作者原文](https://www.alexkulesza.com/pubs/dpps_fnt12.pdf) | 对 PSD L 核，概率与主子式行列式成正比，固定 k 的 MAP 最大化 logdet。 | 本地用 PSD 投影与质量权重，作为 DPP 强对照。D402 的 Facility 项和离群项不等价于 DPP。 | 本文原始源码未核查 |
| D402 | Lin、Bilmes，*A Class of Submodular Functions for Document Summarization*，ACL 2011，P11-1052。[原文](https://aclanthology.org/P11-1052/) | 用语料相似性构造覆盖与多样性，贪心求摘要子集。标准 Facility 为候选到所选代表的最大相似度的和。 | D402 的覆盖项沿用代表性思想。最小分离项和候选域约束出现后，本轮没有主张整个目标仍具次模近似保证。 | 未核查 |

[全量原创性核查](../P140_Literature_Novelty_Audit.md)
