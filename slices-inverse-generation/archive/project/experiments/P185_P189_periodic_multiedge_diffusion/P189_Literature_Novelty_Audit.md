# 相关工作与新颖性边界

本次直接查阅日期为 2026-12-03。

| 原始来源 | 已有机制 | 当前边界 |
|---|---|---|
| Austin 等，[D3PM](https://papers.nips.cc/paper/2021/hash/958c530554f78bcd8e97125b70e6973d-Abstract.html) | absorbing 等结构化离散转移 | 通用可控噪声及吸收态并非本文机制独有 |
| Vignac 等，[DiGress](https://arxiv.org/abs/2209.14734) 与[作者代码](https://github.com/cvignac/DiGress/blob/main/src/diffusion_model_discrete.py) | 节点/普通每端点对多类离散边扩散 | 此项目多周期镜像用多个存在通道，通用图 Transformer 相同 |
| Chen 等，[EDGE](https://proceedings.mlr.press/v202/chen23k.html) 与[官方代码](https://github.com/tufts-ml/graph-generation-EDGE) | 删除边造成稀疏图，使用度及活动节点引导 | 结构化图生成和计数/度信号已有直接先例，度和本项目同端点镜像数量有区别 |
| Zhang 等，[MG-DIFF](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0331450) 和[作者源码](https://github.com/zhang-xuan1314/MG-Diff) | 分子图 mask-and-replace、padding、片段条件恢复，论文对每个端点对定义一个 one-hot 键类别 | 其多类边编码没有增加周期像移集合 |
| [WyckoffDiff](https://arxiv.org/abs/2502.06485) | 用 Wyckoff 占位编码晶体并在离散空间扩散 | 晶体离散扩散已有直接先例，表示对象为位置占位 |
| Zhang 等，[NSPSG](https://proceedings.mlr.press/v306/zhang26fh.html) | 硬约束离散投影与神经符号反向采样 | 通用约束去噪已存在。本阶段未采用证书或 Gauge 投影 |
| Chen 与 Liu，[Conditional Bernoulli](https://www3.stat.sinica.edu.tw/statistica/oldpdf/A7n44.pdf) | 条件数量的 Bernoulli、递推加权子集抽样 | 数量条件集、基本对称多项式和高效归一化均为已知方法 |
| Rezatofighi 等，[DeepSetNet](https://arxiv.org/abs/1611.08998) 与[集合数量和状态联合学习](https://arxiv.org/abs/1709.04093) | 集合数量头和置换不变状态分布 | 数量头加集合概率的分解并非新结构 |
| Sahoo 等，[Block Diffusion](https://arxiv.org/abs/2503.09573) | 块划分与块内离散扩散 | 通用分块思想有先例。该工作研究序列块，PMD 的语义分组来自同一端点对的周期镜像 |

| Xu 等，[MoDiff](https://doi.org/10.1145/3711896.3737053) 和[作者正文](https://chenhao-ma.github.io/papers/KDD25modiff.pdf) | 基于 motif 分解的时间图谱扩散 | 图子结构语义建模已有相关经验。其生成对象是时间图 motif，和固定端点同组的 27 像移通道不同 |
| Dwivedi 与 Bresson，[Graph Transformer](https://arxiv.org/abs/2012.09699) | 图结构 Transformer 归纳偏置 | 骨干注意力和节点条件是已知设计 |
| Niu 等，[多通道置换等变图生成](https://proceedings.mlr.press/v108/niu20a.html) | 多通道等变 GNN 的图分数生成 | 本轮通道是带整数像移的布尔边集合，未宣称神经网络等变 |

在查阅范围内未确认与「SLICES 有符号周期通道、端点同组吸收时钟、部分观察固定数量抽样」三项完全一致的公开系统。此处只能写特定实现与消融证据。标准定数量子集分布、DP、Graph Transformer 均不能单独作为原创。P123 的 79.67% 属于完整周期图中多重边出现率。P125 的 +0.041% 属于连续坐标回归，两者均无法替代本轮离散条件依赖及自由生成对照。P179 扩展规约的有限词表问题本轮不重启。
