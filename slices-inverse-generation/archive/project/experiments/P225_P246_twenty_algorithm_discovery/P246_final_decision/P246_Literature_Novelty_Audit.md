# 三篇原始近邻及历史区别

每卡的 Literature_Audit.md 列出可核验作者代码入口、论文 URL、2026-12-06 访问日期和四类比较。部分作者代码或原文段落未核实。没有以有界检索宣称领域首次。

| 方向 | 原论文 | 机制重叠与区别 |
|---|---|---|
| I01 | [Perdikaris 等：非线性多保真信息融合](https://pmc.ncbi.nlm.nih.gov/articles/PMC5332612/)；[Kennedy 和 O’Hagan：用快近似预测复杂代码输出](https://doi.org/10.1093/biomet/87.1.1)；[Kendall 和 Gal：两类预测不确定性](https://arxiv.org/abs/1703.04977) | DDCG 用生成候选的经验分布进行搜索。此处校准的是已知结构的同身份标签误差，发生在条件监督。P76R 有形成能单轴外部审计。 |
| I02 | [CcGAN](https://arxiv.org/abs/2011.07466)；[RvS](https://arxiv.org/abs/2112.10751)；[Decision Transformer](https://arxiv.org/abs/2106.01345) | 原 PARL 按窗口重标注已冻结。变量宽度是额外用户输入维度。固定宽度版本与点输入等价，不能申报新增可控性。 |
| I03 | [Gradient Surgery for Multi-Task Learning](https://arxiv.org/abs/2001.06782)；[GradNorm](https://proceedings.mlr.press/v80/chen18a.html)；[Conflict-Averse Gradient Descent](https://arxiv.org/abs/2110.14048) | P76 双向属性头可作为真监督接口先例。P195 原始联合生成只有单一 Token CE，字段梯度切片不是两个生成任务。 |
| I04 | [FixMatch](https://arxiv.org/abs/2001.07685)；[Co-teaching](https://arxiv.org/abs/1804.06872)；[Mean Teacher](https://arxiv.org/abs/1703.01780) | 与 I01 概率卷积互相区分。P65/P76R 代理可靠性和归属审计是必要前置。 |
| I05 | [Curriculum Learning](https://doi.org/10.1145/1553374.1553380)；[Self-Paced Learning](https://papers.nips.cc/paper/2010/hash/e57c6b956a6521b28495f2886ca0977a-Abstract.html)；[Competence-based Curriculum Learning for NMT](https://aclanthology.org/N19-1119/) | P21/P22 已测条件和 EOS 课程。二维支持不是 EOS 本身，但无曝光匹配时只改变训练经验分布。 |
| I06 | [HyperNetworks](https://arxiv.org/abs/1609.09106)；[LoRA](https://arxiv.org/abs/2106.09685)；[FiLM](https://arxiv.org/abs/1709.07871) | P79/P80 的固定低秩 LoRA 不随属性改变 W。P17 Cross-Attention 是外部属性路由，不等同输入条件化低秩矩阵。 |
| I07 | [Hindsight Experience Replay](https://arxiv.org/abs/1707.01495)；[RvS](https://arxiv.org/abs/2112.10751)；[FUDGE](https://arxiv.org/abs/2104.05218) | 原 PARL 重标注是同窗给正标签，不能复开。跨条件配对且不把窗外结构当作正例才有区别。 |
| I08 | [REINFORCE](https://doi.org/10.1007/BF00992696)；[Integrated Gradients](https://arxiv.org/abs/1703.01365)；[FUDGE](https://arxiv.org/abs/2104.05218) | P38 已有合法 Token 替换和合理结构/多样性归因。新的双属性信用必须有同口径端点性质。 |
| I09 | [Order Matters](https://arxiv.org/abs/2106.06189)；[GraphRNN](https://proceedings.mlr.press/v80/you18a.html)；[Janossy Pooling](https://arxiv.org/abs/1811.01900) | P62 单 Seed 正信号，P63 三 Seed 强对照未通过，P105 全轨道重要性提议无可证支持。 |
| I10 | [SLICES](https://www.nature.com/articles/s41467-023-42870-7)；[SimCLR](https://arxiv.org/abs/2002.05709)；[BYOL](https://arxiv.org/abs/2006.07733) | P20/P103/P104 与 P108–P110 已测多视图或前缀漂移，P110 的闭合为主端点区间落在实际意义带内。 |
| I11 | [T5](https://arxiv.org/abs/1910.10683)；[BART](https://arxiv.org/abs/1910.13461)；[GraphMAE](https://arxiv.org/abs/2205.10803) | P27 用无标签预训与条件迁移未放行，P44 已直接尝试完整事件去噪并实测端点。 |
| I12 | [PICARD](https://aclanthology.org/2021.emnlp-main.779/)；[Grammar-Constrained Decoding](https://aclanthology.org/2023.emnlp-main.674/)；[Better & Faster LLMs via Multi-token Prediction](https://arxiv.org/abs/2404.19737) | 与 PRA/NIAM 只作用于端点引用不同。与 P33 草稿阶段特征不同，此处状态进入同一生成主头训练。 |
| I13 | [PICARD](https://aclanthology.org/2021.emnlp-main.779/)；[Grammar-Aligned Decoding](https://arxiv.org/abs/2405.21047)；[Grammar-Constrained Decoding](https://aclanthology.org/2023.emnlp-main.674/) | MLE+软合法质量或仅端点损失见 P19/P99。新路线直接把冻结全位置 C2 合法集合用于续训归一化。 |
| I14 | [Curriculum Learning](https://doi.org/10.1145/1553374.1553380)；[Self-Paced Learning](https://papers.nips.cc/paper/2010/hash/e57c6b956a6521b28495f2886ca0977a-Abstract.html)；[Competence-based Curriculum Learning for NMT](https://aclanthology.org/N19-1119/) | P22、P30 的 EOS 难度课程是直接先例。动态使用可行性特征可与旧静态排序区分。 |
| I15 | [DAgger](https://proceedings.mlr.press/v15/ross11a.html)；[Scheduled Sampling](https://arxiv.org/abs/1506.03099)；[Professor Forcing](https://arxiv.org/abs/1610.09038) | 旧 P37 教师在学生前缀上提供软标签。这里要求后缀来自同一真实材料，证书比教师分布更严格。 |
| I16 | [GraphMAE](https://arxiv.org/abs/2205.10803)；[GraphCL](https://arxiv.org/abs/2010.13902)；[Better & Faster LLMs via Multi-token Prediction](https://arxiv.org/abs/2404.19737) | P53/P54 预测具体端点局部周期关系。完整图的规约不变量全局监督可独立比较，切勿把秩强约束重开。 |
| I17 | [FiLM](https://arxiv.org/abs/1709.07871)；[Decision Transformer](https://arxiv.org/abs/2106.01345)；[FUDGE](https://arxiv.org/abs/2104.05218) | P141–145 已测性质排序和结构事件辅助。I12 只有结构状态残差，I17 内容是不同语义阶段对不同属性的不同响应。 |
| I18 | [Distilling the Knowledge in a Neural Network](https://arxiv.org/abs/1503.02531)；[Sequence-Level Knowledge Distillation](https://aclanthology.org/D16-1139/)；[MiniLLM](https://arxiv.org/abs/2306.08543) | P36/P37 已测约束教师；D4 教师是质量与多样性筛选，比单纯约束合法性不同。P153 N09 已考核搜索蒸馏风险。 |
| I19 | [Minimum Risk Training for NMT](https://aclanthology.org/P16-1159/)；[REINFORCE](https://doi.org/10.1007/BF00992696)；[Self-critical Sequence Training](https://arxiv.org/abs/1612.00563) | P32 已执行同机制 MRT 200 更新及真实重建。改变风险名称或超参数不会形成独立创新。 |
| I20 | [Leviathan 等：Speculative Decoding](https://arxiv.org/abs/2211.17192)；[Chen 等：Speculative Sampling](https://arxiv.org/abs/2302.01318)；[SGLang](https://arxiv.org/abs/2312.07104) | P33 已通过精确性但端到端低于同引擎，P107 的 B2 为生产推理基线。局部合法集和精确接受非原创。 |
