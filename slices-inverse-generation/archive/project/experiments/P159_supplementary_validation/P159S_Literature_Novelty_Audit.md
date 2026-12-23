# PEAR-Transformer 相关工作与可证伪的贡献边界

核查日期 2026-12-03（Asia/Shanghai）。以下比较依据论文原文与作者代码。本次为定向检索，覆盖下列领域和项目，不能据此声称绝对首创。

| 工作 | 已有机制 | 与本实验的关系 |
| --- | --- | --- |
| SLICES / MatterGPT | 晶体转换为含元素、端点与镜像的字符串，条件 Transformer 在该字符串上自回归。 | 周期边的三个原始字段、输入属性和图到晶体重建均已有。PEAR 改变的是主干计算单位及边内部的局部预测方式。 [SLICES 原文](https://pmc.ncbi.nlm.nih.gov/articles/PMC10622439/)、[MatterGPT 原文](https://arxiv.org/abs/2408.07608)、[作者源码](https://github.com/xiaohang007/SLICES) |
| GraphRNN | 将图生成分解为节点和边形成序列，使用已生成的图作为条件。 | 分解图生成已有先例。GraphRNN 的建模单位针对一般有限图，本文具体工作是保留周期镜像字段并按原 C2 的原词预算检查周期边。 [论文](https://proceedings.mlr.press/v80/you18a.html) |
| GraphsGPT | Graph2Seq 将分子图编码为 Graph Words，GraphGPT 以边为中心恢复或自回归生成分子图。 | “边作为自回归结构单元”已有直接先例。本文专属实验问题是完整 SLICES 周期边、三字段因子化、原词可逆/合法性保持与实际成本的交集。 [论文](https://proceedings.mlr.press/v235/gao24e.html)、[作者代码](https://github.com/A4Bio/GraphsGPT) |
| GraphDF、分层分子图 | GraphDF 使用可逆离散流构建节点与边。分层图模型预测化学 motif 与连接位置。 | 离散结构动作和层次化图生成已有先例。PEAR 使用条件 Transformer 和周期镜像，无离散流与学习得到的 motif 字典。 [GraphDF](https://proceedings.mlr.press/v139/luo21a.html)、[Hierarchical Molecular Graphs](https://proceedings.mlr.press/v119/jin20a.html) |
| Mat2Seq、CrystaLLM-π | Mat2Seq 从三维晶体构造满足相应不变性的序列。CrystaLLM-π 以连续属性向 CIF 自回归 Transformer 注入条件键值。 | 周期结构表示和晶体条件自回归均已有。PEAR 的无损结论限于经认证的 SLICES 词序与图支持域，CIF 几何仍由固定后端产生。 [Mat2Seq](https://arxiv.org/abs/2503.00152)、[CrystaLLM-π v3](https://arxiv.org/abs/2511.21299v3) |
| 统计分词及分层序列 | BPE 基于频率合并，MEGABYTE 使用固定块和全局及局部两级模型，H-Net 学习动态切块。 | 将多个序列元素合为一个全局位置和主干/局部计算分离属于已有范式。PEAR 的额外可检验变量是周期事件边界以及字段条件路径。 [BPE](https://aclanthology.org/P16-1162/)、[MEGABYTE](https://arxiv.org/abs/2305.07185)、[H-Net](https://arxiv.org/abs/2507.07955) |
| Multi-Token Prediction | 小型输出头在共享主干之后预测多个未来位置，原文作为辅助训练任务。 | 多个未来预测本身已有。PEAR 预测的是同一周期边的三个角色，局部状态显式读入先前字段，三原词成功转移后才进入下一个主干位置。 [MTP](https://proceedings.mlr.press/v235/gloeckle24a.html) |

本项目拟证明的是具体程序的正确性和特定对照下的实际收益。最接近的公开图先例是 GraphsGPT。现有比较缺少严格近等压缩对照时，只能将性能结论归给当前可复验的专用编码与解码实现。固定边事件的形式、周期图语义已有定义，以及分层解码先例，应在论文相关工作中公开交代。

复用 P159 既有原文对照与冻结源码身份作为链路核查补充。[P159 文献审计](../P159_periodic_event_transformer_confirmation/P159_Literature_Novelty_Audit.md)
