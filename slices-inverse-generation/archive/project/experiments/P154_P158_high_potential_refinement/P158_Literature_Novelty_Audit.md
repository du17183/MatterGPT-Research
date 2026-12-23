# P158 原创性核查

核查日期 2026-12-02（Asia/Shanghai）。以下定位限于列出的原始论文和作者代码。没有据此认定任何通用算法首创。

| 方向 | 初级来源、作者、会刊与官方代码 | 机制与原任务 | 本项目可检验的新部分 |
| --- | --- | --- | --- |
| N05 | Sener 与 Savarese，ICLR 2018，[Core-set](https://arxiv.org/abs/1708.00489)，[作者代码](https://github.com/ozansener/active_learning_coreset) | 以覆盖半径选择图像标注子集 | 同组成内的属性差分与固定已标锚点。已包含覆盖基线 |
| N05 | Ash、Zhang、Krishnamurthy、Langford、Agarwal，ICLR 2020，[BADGE](https://arxiv.org/abs/1906.03671)，[作者代码](https://github.com/JordanAsh/badge) | 从高幅度且相互分散的假想梯度嵌入选样，结合不确定性与多样性 | 用同组成的预测差分幅度与 Ridge 杠杆引导顺序获取，仍属于主动学习组合，需要赢 A4 和 A6 |
| N05 | Konyushkova、Sznitman、Fua，NeurIPS 2017，[Learning Active Learning from Data](https://proceedings.neurips.cc/paper/2017/hash/8ca8da41fe1ebc8d3ca31dc14f5fc56c-Abstract.html)，作者代码未核查 | 从历史状态学习给分类模型带来误差下降的采集策略 | 本轮直接用固定结构特征和有预算的配对模拟，未学习策略本身 |
| N07 | Yu、Simig、Flaherty、Aghajanyan、Zettlemoyer、Lewis，NeurIPS 2023，[MEGABYTE](https://arxiv.org/abs/2305.07185)，独立作者实现地址未核查 | 固定 patch，局部与全局自回归；文本、图像、音频 | 周期边是可以无损展开的明确语义单元，需用结构终点证明收益 |
| N07 | Pagnoni 等，ACL 2025，[Byte Latent Transformer](https://aclanthology.org/2025.acl-long.453/)，[作者代码](https://github.com/facebookresearch/blt) | 下一个字节熵决定动态 patch；字节级语言建模 | 熵切换与可变粒度本身均已有，差异只能落在周期语法状态、合法多字段支持与固定质量下计算 |
| N07 | Hwang、Wang、Gu，ICLR 2026，[Dynamic Chunking for End-to-End Hierarchical Sequence Modeling](https://arxiv.org/abs/2507.07955)，[作者代码](https://github.com/goombalab/hnet) | 可学习分块与层次序列建模，字节语言模型做数据/计算匹配 | 若未来引入因果路由，必须在普通固定粒度和熵路由基础上给出新的实测增量 |
| N07/P157 | Xiao 等，Nature Communications 2023，[SLICES](https://www.nature.com/articles/s41467-023-42870-7)，[作者源码](https://github.com/xiaohang007/SLICES) | 以周期图的元素、端点和整数平移实现可逆字符串表示与晶体重建 | 已有原语法直接冻结，本轮比较粒度和续写预算 |
| N03-L | Zhao、Brekelmans、Makhzani、Grosse，ICML 2024，[Twisted SMC](https://proceedings.mlr.press/v235/zhao24c.html)，[作者代码](https://github.com/Silent-Zebra/twisted-smc-lm) | 用学习的 twist 近似终端势与序列推断，语言模型实验 | C2 状态与周期图可编辑度只是领域适配，未实现重要性校正时不能称无偏 SMC |
| N03-L | Cui 等，Findings ACL 2026，[Dual-Phase Adaptive Inference](https://aclanthology.org/2026.findings-acl.511/)，[作者预印本](https://arxiv.org/abs/2509.25420)，独立代码发布未核查 | 将规划与执行分段，奖励反馈决定停止和再分配预算，数学及编程推理 | 延后分支与动态分配均有近邻。可写的新部分需要证实可编辑性在普通价值之外带来效率增量 |

本轮的正向证据主要落在任务专用序列表示与实际训练/推理诊断。未进行任选关键词的系统综述。表中未核查的代码地址不作为复现依据。
