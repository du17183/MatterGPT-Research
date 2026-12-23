# 文献定位与增量贡献

出处核查日期为 2026-12-10。文献自身报告与本文结论分开。

| 文献与入口 | 先例 | 本文的具体增量及界限 |
| --- | --- | --- |
| Xiao 等，2023，*An invertible, invariant crystal representation for inverse design of solid-state materials using generative deep learning*，[Nature Communications](https://doi.org/10.1038/s41467-023-42870-7) | SLICES 周期结构表示；SLI2Cry 的图几何、修正 GFN-FF 和势函数精修 | 复用表示及重建分层。C2 针对固定词表可寻址与动态闭合；B3 针对本地冻结 P96 的数值执行 |
| Chen 等，2024，*MatterGPT*，[arXiv:2408.07608](https://arxiv.org/abs/2408.07608) | 基于 SLICES 的条件 next-token Transformer | 权重固定，比较生成约束；固定形成能和组成条件，带隙参考命中为代理终点 |
| Geng 等，2023，*Grammar-Constrained Decoding for Structured NLP Tasks without Finetuning*，[EMNLP](https://aclanthology.org/2023.emnlp-main.674/) | 输入依赖文法与生成限制 | C2 使用 SLICES 前缀已声明节点、半边进度、局部预算和覆盖集合构造动态掩码，对晶体重建结局做配对评价 |
| Willard 与 Louf，2023，*Efficient Guided Generation for Large Language Models*，[arXiv:2307.09702](https://arxiv.org/abs/2307.09702) | 自动机状态与词表索引 | C2 的增量来自结构状态及闭合下界，通用 token masking 沿用已有思想 |
| You 等，2018，*GraphRNN*，[ICML](https://proceedings.mlr.press/v80/you18a.html) | 自回归分解节点和边 | C2 面向预训练的周期边三元组序列；保留现有输出空间 |
| Delgado-Friedrichs 与 O’Keeffe，2005，*Crystal nets as graphs: Terminology and definitions*，[JSSC](https://www.sciencedirect.com/science/article/pii/S002245960500263X) | 周期 net、商图与向量标记 | C2 使用前缀覆盖约束，完整周期秩、几何可识别性仍由后端分析 |
| Byrd、Lu、Nocedal 与 Zhu，1995，*A Limited Memory Algorithm for Bound Constrained Optimization*，[SIAM](https://doi.org/10.1137/0916069) | 受边界约束的 L-BFGS-B | B3 保留该优化器，控制被批量执行的 FD 目标顺序和物理评价预算 |
| SciPy 1.15.3，[L-BFGS-B 接口](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.optimize.fmin_l_bfgs_b.html) 与 [数值导数接口](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.differentiate.derivative.html) | 支持有限差分，且文档明示数值求导时 maxfun 可能被突破；向量输入可用于数值导数 | B3 区分原生停止和严格物理预算，在完整 FG 单位拒绝，保持边界差分和求解状态 |
| Higham，1993，*The Accuracy of Floating Point Summation*，[SIAM](https://doi.org/10.1137/0914050) | 浮点求和精度和累加次序 | B3 用与冻结目标相同的次序和 FP64 运算合同，并验证目标项、梯度与全求解轨迹 |
| Demmel、Ahrens 与 Nguyen，2016，*Efficient Reproducible Floating Point Summation and BLAS*，[UC Berkeley 报告](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2016/EECS-2016-121.html) | 可复现求和和 BLAS | B3 本目标复现指定原实现的结果，利用该约束下的保序批量计算；跨架构/任意顺序的可复现性未建立 |

本论文贡献以特定结构化解码和特定几何重建工作负载上的机制与证据成立。有限差分、FP64、批量运算和 grammar-constrained decoding 均引用前人。
