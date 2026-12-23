# P205 文献与原创性边界

核查日期为 2026-12-04。查新范围包括材料组成模型、结构条件生成、生成后反馈、前缀价值、奖励解码和选择性转交。表内结论来自原文或作者公开源码。检索范围无法支持全球首创声明。

| 路线 | 已直接核查的先例 | 对 DCSG 的约束 |
|---|---|---|
| 化学计量生成 | MatGAN 从组成编码学习概率分布，报告化学有效性和新颖性。公开论文另讨论把化学计量传给后续结构搜索。Crystal Composition Transformer 用按电负性排序的展开计量序列和空缺填充；作者 BLMM 仓库提供相应训练入口 | 生成化学式、按电负性排序、用 Transformer 发元素均已有先例。参考 [MatGAN 原文](https://doi.org/10.1038/s41524-020-00352-0) · [CCT 原文](https://onlinelibrary.wiley.com/doi/full/10.1002/advs.202304305) · [BLMM 源码](https://github.com/usccolumbia/blmm) |
| 仅组成属性预测 | CrabNet 从元素和比例预测材料属性，忽略具体晶体几何；作者公开代码和权重 | 必须把单独的属性预测和真实下游成功概率做消融。参考 [CrabNet 原文](https://www.nature.com/articles/s41524-021-00545-1) · [作者源码](https://github.com/anthony-wang/CrabNet) |
| 结构条件生成 | MatterGen 对原子类别、分数坐标和晶胞联合扩散，并按预定义目标属性进行条件微调。MatterGPT 已用 SLICES Transformer 做单性质和双性质逆向生成 | 双属性输入、组成条件或扩散拓扑本身无法构成新增机制。参考 [MatterGen 原文](https://www.nature.com/articles/s41586-025-08628-5) · [源码](https://github.com/microsoft/mattergen) · [MatterGPT 原文](https://arxiv.org/abs/2408.07608) |
| 下游可行性反馈到组成生成 | Composable Crystals §3.2 用 VQ 概念组合做中间变量。作者先解码晶体，对候选检查 V.S.U.N，再以通过样本微调组成 DDPM。代码标出生成、筛选、微调与最终下游 DDPM 的独立阶段 | **存在最接近的实质先例。** 其组成指局部结构概念编码，本轮提出的是元素和绝对计量。可比较的新增点必须落实到冻结拓扑的真实重复成功标签、校准与在线同预算收益，广义的下游反馈不具独占性。参考 [原文 §3.2](https://arxiv.org/html/2605.14769v1#S3.SS2) · [训练流程](https://github.com/liun-online/Compositional_Crystal_Generation#training-pipeline) · [筛选入口](https://github.com/liun-online/Compositional_Crystal_Generation/blob/main/VII_filter_vsun_compo.py) |
| 材料奖励学习 | MatInvent 在完整晶体上评价属性与质量，用奖励加权 KL、策略梯度、经验回放和多样性过滤微调扩散生成器 | 冻结下游、学习部署时的成功率与直接奖励整体微调存在差别。使用后验属性奖励或把高价值组成塞回训练池已和现有方向重叠。参考 [原文](https://www.nature.com/articles/s42256-026-01334-5) · [官方固定版本及许可](https://github.com/schwallergroup/matinvent/releases) |
| 前缀未来属性及价值 | FUDGE 从部分序列预测未来属性，通过  Bayes 修正基座采样。RAD 用可缓存的单向奖励模型对生成 Token 的概率重加权。NeuroLogic A*esque 使用前瞻启发式搜索 | 每个 Token 利用未来结果或将价值加到 logits 上已有直接先例。必须比较使用同监督的 FUDGE/RAD 型基准、完整组成后排序和普通 Beam 预算。参考 [FUDGE](https://aclanthology.org/2021.naacl-main.276/) · [FUDGE 源码](https://github.com/yangkevin2/naacl-2021-fudge-controlled-generation) · [RAD](https://openreview.net/forum?id=I13VHLJjLO) · [NeuroLogic A*esque](https://arxiv.org/abs/2112.08726) |
| 分类器引导与选择转交 | 分类器引导使用外部分类器影响生成，CFG 合并条件与无条件分支评分。Learning to Defer 把下游专家正确性与代价用于选择预测或转交 | 简单重排或转交判断可以来自已有理论。DCSG 要单独拿出计算预算下产生实际合格结构的收益。参考 [分类器引导](https://arxiv.org/abs/2105.05233) · [CFG](https://arxiv.org/abs/2207.12598) · [Learning to Defer 原文](https://proceedings.mlr.press/v119/mozannar20b.html) · [作者代码](https://github.com/clinicalml/learn-to-defer) |

【无法核查】在本次检索的原始论文和源码中，未定位到与本项目同时满足以下四项的实现。两真实物性条件的化学计量前缀、同冻结周期拓扑的固定预算重复、联合代理命中的校准成功概率、等预算的真实前缀收益对照。缺少完全相同的组合并不能支持新算法声明。

【由数据推断】如果继续研究，需要把预算相关的随机下游成功与候选重复风险作为实质设计变量。例如有观测下游参数不确定性时，可以估计预算内至少一次命中的概率；基于这一量的任意重权仍需要同成本强对照。只将候选标签换成成功率，然后进行固定 `exp(βQ)` 引导，和 FUDGE、RAD 共享主要计算机制。

【已直接核查】本地 P28 已做 FUDGE 类前缀引导的旧 Pilot，C0 和 C2 的命中增量均为 0，按原门关闭三 Seed。此次 DCSG 的新增量如果成立，需要是可部署的重复下游成功预算模型与组成条件场景。P28 的属性信号和任务口径有差异，旧阴性不直接替代本轮交叉结果。 [P28 冻结决定](../../P28_fudge_mbr/data/final_decision.json)

MatGAN 原论文的代码可用性条款要求联系作者。该项核查依据原文方法和讨论范围，未取得官方实现供逐函数查核。 [代码可用性原文](https://www.nature.com/articles/s41524-020-00352-0#Sec12)
