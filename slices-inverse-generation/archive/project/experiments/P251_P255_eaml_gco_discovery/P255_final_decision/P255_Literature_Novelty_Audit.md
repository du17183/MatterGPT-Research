# EAML 与 GCO 原始文献及源码对照

访问日期 2026-12-06。下述核对用于界定方法先例，未运行外部作者实验。

## EAML

- 有潜在序列或排序变量时求和是既有概率目标。Order Matters 以图和节点序的联合概率为基础，用可学习 proposal 和变分下界近似边缘化。有限 SLICES 轨道的精确求和只是特定可枚举限制。该论文不支持“任意序列化精确枚举”或 P251 新颖性优先。 [ICML 原文](https://proceedings.mlr.press/v139/chen21j.html) · [作者代码](https://github.com/tufts-ml/graph-generation-vi)
- Group-Theoretic Data Augmentation 对轨道上的损失平均以折叠变换噪声。Janossy Pooling 平均有序模型特征来得到置换不变读出。随机 SMILES 枚举亦早已用于序列材料/分子邻域之外的分子任务。P251 的裸概率求和与平均特征、平均 NLL 分清。 [JMLR 原文](https://jmlr.org/papers/v21/20-163.html) · [Janossy Pooling 原文](https://arxiv.org/abs/1811.01900) · [随机 SMILES 原论文](https://link.springer.com/article/10.1186/s13321-019-0393-0)
- SLICES 的周期增益、表示变换和重建来自原工程。MatterGPT 已按多属性条件训练自回归 Transformer。新工作使用其冻结 checkpoint、Tokenizer 与 C2，变化在认证局部轨道、完整似然与等预算对照。 [MatterGPT 原文](https://arxiv.org/abs/2408.07608) · [SLICES 及 MatterGPT 作者仓库](https://github.com/xiaohang007/SLICES)

最强本地先例是 P29 等曝光随机增强、P62/P63 完整 EOS 似然训练和硬挑选控制、P105 的重要性采样分析。P63 在三训练 Seed 中有限标准目标对 Hard-Min 均值 −0.27 pp、Seed 95% CI [−2.34,+1.80]。P225 的 I09 使用大幅边重排的 40 个严格对，也记录接近一的后验 ESS。此处改为三个早期事件的短循环轨道，动机是降低软选择退化，**没有发明边缘似然本身**。有限轨道提高生成帮助只能依赖 P252 实测强对照。

## GCO

- GradNorm 用梯度幅度对齐多任务训练速率，PCGrad 对负点积梯度去掉与另一任务冲突的分量，CAGrad 优化整体兼顾最差局部方向，Nash-MTL 将多任务更新看成梯度收益谈判。普通协调均已有公开算法。 [GradNorm](https://proceedings.mlr.press/v80/chen18a.html) · [PCGrad](https://arxiv.org/abs/2001.06782) · [作者实现](https://github.com/tianheyu927/PCGrad) · [CAGrad](https://arxiv.org/abs/2110.14048) · [作者实现](https://github.com/Cranial-XIX/CAGrad) · [Nash-MTL](https://proceedings.mlr.press/v162/navon22a.html) · [作者实现](https://github.com/AvivNavon/nash-mtl)
- 多任务优化也可直接寻求 Pareto 驻点。缺失条件的统一训练原则在 classifier-free diffusion 中已有，P29 亦实做形成能单条件的学习 null。这里只为形成能与带隙的自回归任务创建两套确切可训练条件。相关出处不证明该共享 Transformer 有负梯度。 [多目标学习原文](https://arxiv.org/abs/1810.04650) · [作者代码](https://github.com/isl-org/MultiObjectiveOptimization) · [条件缺失概念](https://arxiv.org/abs/2207.12598)
- P225 原 I03 的 11/12 冲突来自组成特征的两个线性回归任务。P253 的 AR 数据梯度，与辅助头回归梯度应分开检验。若经同层/阶段/种子检验后看不到真实冲突，普通投影不存在支持它的诊断信号。

未核查所有领域版本。可写的新意上限是有可证增量的晶体特定机制和同预算端点实证。
