# 2006–2026 研究脉络

访问日期 2026-12-06。选取与两条试验直接相关的已核验原始来源，未按工作数量推断新颖性。

| 时间 | 已有机制 | 对 EAML/GCO 的约束 |
| --- | --- | --- |
| 2006–2007 | HCRF 对隐变量状态边缘化 | 结构目标上求和已有数学先例。[原文记录](https://pubmed.ncbi.nlm.nih.gov/17699927/) |
| 2013–2014 | VAE 以 variational 边缘似然下界训练，Seq2Seq 逐 token 分解完整条件序列概率 | 估计器下界、裸样本似然和每词平均应区分。[VAE](https://arxiv.org/abs/1312.6114) · [Seq2Seq](https://arxiv.org/abs/1409.3215) |
| 2017–2019 | SMILES 枚举和随机序列增强用于分子生成 | 合法序列视图的随机增强已有先例。[枚举原文](https://arxiv.org/abs/1703.07076) · [随机 SMILES 原文](https://link.springer.com/article/10.1186/s13321-019-0393-0) |
| 2018 | GradNorm、学习不确定度的任务权重、多目标 Pareto 优化 | 幅度、客观目标定义和方向冲突是三个不同问题。[GradNorm](https://proceedings.mlr.press/v80/chen18a.html) · [不确定性权重](https://arxiv.org/abs/1705.07115) · [Sener/Koltun](https://arxiv.org/abs/1810.04650) |
| 2018–2019 | Janossy Pooling 对排序平均，GraphRNN/GRAN 自回归生成图 | 排序与结构似然已分开建模。[Janossy](https://arxiv.org/abs/1811.01900) · [GraphRNN](https://proceedings.mlr.press/v80/you18a.html) · [GRAN](https://arxiv.org/abs/1910.00760) |
| 2020 | 群论增强分析与 PCGrad | 增强可表示轨道上的期望损失，梯度投影本身已有。[增强](https://jmlr.org/papers/v21/20-163.html) · [PCGrad](https://arxiv.org/abs/2001.06782) |
| 2021 | 图节点序边缘化，CAGrad，解析约束生成 | EAML 有直接图建模先例。任务协调与语法合法性是不同的控制边界。[Order Matters](https://arxiv.org/abs/2106.06189) · [CAGrad](https://arxiv.org/abs/2110.14048) · [PICARD](https://aclanthology.org/2021.emnlp-main.779/) |
| 2022 | Nash-MTL 与共享模型条件缺失训练 | GCO 要明确任务定义并超过已有强协调方法。[Nash-MTL](https://proceedings.mlr.press/v162/navon22a.html) · [Classifier-Free Diffusion Guidance](https://arxiv.org/abs/2207.12598) |
| 2023–2024 | SLICES、MatterGPT 多属性 Transformer | 本地先例约束内容与原生接口。[作者源码](https://github.com/xiaohang007/SLICES) · [MatterGPT](https://arxiv.org/abs/2408.07608) |
| 2026 本项目 | P29、P62/P63、P105、P225 已检验增强、有限轨道软与硬目标及组内采样偏差 | 新三循环只改变可认证轨道及退化强度。GCO 真生成任务与旧线性探针不同。只有真实等预算优势可支持独立贡献。 |
