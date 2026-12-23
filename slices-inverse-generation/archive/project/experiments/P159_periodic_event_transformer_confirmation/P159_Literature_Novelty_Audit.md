# P159 文献与独立算法边界

**核查日期 2026-12-03（Asia/Shanghai）。** 定向检索 SLICES、Periodic graph、edge event、polymer/motif、Wyckoff、Mat2Seq、CrystaLLM、BPE/Unigram、MTP 与动态分块的原文及作者仓库。下表及机器可读对照记录最接近设计。该检索覆盖已列公开来源。

| 方向 | 原文及来源 | 关键差异 |
| --- | --- | --- |
| 已有周期图表示 | Hang Xiao 等，Nature Communications 2023，[SLICES](https://www.nature.com/articles/s41467-023-42870-7)，[源代码](https://github.com/xiaohang007/SLICES) | 单词已经包含元素、端点和周期镜像。周期图与图到晶体流程属于已有工作。P159 将既有完整边作为自回归主干单位。 |
| 条件基座 | Yan Chen 等，[MatterGPT](https://arxiv.org/abs/2408.07608)，[作者仓库](https://github.com/xiaohang007/SLICES) | 目标属性作为条件，原模型以 SLICES 逐词预测。冻结基座与等参数重训对照承担不同角色。 |
| 对称性先验 | Wang、Xu、Han、Nie、Xiao、Yan，[SLICES-PLUS](https://arxiv.org/abs/2410.22828)，[作者仓库](https://github.com/xiaohang007/SLICES) | 以 Wyckoff 操作扩充表示。P159 保留已声明的原词和镜像标签，改变计算单位。 |
| 不变表示 | Keqiang Yan 等，NeurIPS 2024，[Mat2Seq](https://proceedings.neurips.cc/paper_files/paper/2024/hash/e23133d34964a0a09f6d076fc4b922a4-Abstract-Conference.html)，[实现](https://github.com/divelab/AIRS) | 晶胞、空间群和不可约原子集坐标的序列化，实数舍入到四位；空间群压缩是不同机制。P159 的可逆性是对既定 SLICES 词串和其周期图。 |
| CIF 语言模型 | Antunes、Butler、Grau-Crespo，Nature Communications 2024，[CrystaLLM](https://www.nature.com/articles/s41467-024-54639-7)，[源码](https://github.com/lantunes/CrystaLLM) | 输入输出为 CIF 字段序列。该设计以文本描述晶胞和位置，未据此给 P159 赋予周期图独立创新。 |
| 统计分词 | Sennrich、Haddow、Birch，ACL 2016，[BPE](https://aclanthology.org/P16-1162/)，[作者代码](https://github.com/rsennrich/subword-nmt)；Kudo，ACL 2018，[Unigram](https://aclanthology.org/P18-1007/)，[SentencePiece](https://github.com/google/sentencepiece) | 频率合并与分词概率可以无损编码字符串，却不要求合并块对齐周期边；必须与实际压缩率匹配方案比较。 |
| 分层图生成 | Jin、Barzilay、Jaakkola，ICML 2020，[Hierarchical Molecular Graphs](https://proceedings.mlr.press/v119/jin20a.html)，[代码](https://github.com/wengong-jin/hgraph2graph) | 先选分子 motif 再定位 attachments；强近邻机制。P159 用整数周期边三字段，同一冻结 C2 负责端点合法性。 |
| 分层自回归 | Yu 等，NeurIPS 2023，[MEGABYTE](https://proceedings.neurips.cc/paper_files/paper/2023/hash/f8f78f8043f35890181a824e53a57134-Abstract.html)；Pagnoni 等，ACL 2025，[BLT](https://aclanthology.org/2025.acl-long.453/)，[代码](https://github.com/facebookresearch/blt)；Hwang、Wang、Gu，[H-Net](https://arxiv.org/abs/2507.07955)，[代码](https://github.com/goombalab/hnet) | 既有固定 patch、熵切分和动态层级；主-局部预测分离属于已有家族。P159 保留完整边的结构状态与原词转移，使用轻量条件读出。 |
| 动态引用及多步目标 | Vinyals、Fortunato、Jaitly，NeurIPS 2015，[Pointer Networks](https://papers.nips.cc/paper_files/paper/2015/hash/29921001f2f04bd3baee84a12e98098f-Abstract.html)；Gloeckle 等，ICML 2024，[MTP](https://proceedings.mlr.press/v235/gloeckle24a.html) | 指针网络使用位置上的注意力概率，MTP 用多个未来位置监督。P159 使用共享固定词义头，冻结 C2 提供动态支持；因子化的变量是同一边字段。 |

计算机层面的候选贡献是固定周期事件的可逆表示、在原始预算和 C2 合法集合上联合使用这种表示、以及同质量下实际全局调用减少。公开方法已有图层级、压缩和字段依赖。是否有实质创新须由强 BPE、字段消融、质量护栏和实际系统时间一起支持。未以新命名主张首创。

补查较新的 [CrystaLLM-π v3，Bone 等，2026-06-22](https://arxiv.org/abs/2511.21299)，[论文复现代码](https://github.com/C-Bone-UCL/CrystaLLM-pi-paper)。原文 §V.4 按 CIF 词逐步自回归，采用属性残差条件和候选过滤/困惑度选择。其数字和固定 CIF 词的额外训练目标，以及空间群/成分验证，与周期边三字段组成一个全局位置的设计有明确任务边界。
