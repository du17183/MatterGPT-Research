# P199 文献与新颖性核查

检索与核查日期为 2026-12-03。文献原文和代码仓库为主。以下范围支持具体机制去重，不能证明研究方向的穷尽性。

| 原始来源 | 已核实方法 | 与本实验的关系 |
|---|---|---|
| [MatterGPT](https://arxiv.org/abs/2408.07608) 与 [作者发布](https://doi.org/10.5281/zenodo.13324579) | SLICES 上自回归 Transformer，包含形成能、带隙与多属性逆向设计 | 双属性本身是既有任务。P197 使用本地冻结 v4.0.2 模型结构和 183 词表，改用已知条件一致的训练与采样接口 |
| [DiGress 原文](https://arxiv.org/abs/2209.14734) 与 [作者代码](https://github.com/cvignac/DiGress) | 分类节点/边的离散扩散、图级条件生成，边际保持转移 | P196 用固定元素集合与周期平移二元通道、吸收式掩码，没复刻其边际保持前向核。条件图扩散已有先例 |
| [MatterGen 原文](https://www.nature.com/articles/s41586-025-08628-5) 与 [Microsoft 源码](https://github.com/microsoft/mattergen) | 原子类型、周期坐标、晶胞同时扩散，可针对条件微调并使用 CFG | P196 生成显式周期边，再走 P96 几何恢复。原论文的质量与属性收益不外推到本实验 |
| [Classifier-Free Diffusion Guidance](https://arxiv.org/abs/2207.12598) | 条件/无条件共同训练及插值或外推 | D2 属强对照。双属性同时丢弃 15%，推理在二元分布的 logit 上组合 |
| [Accelerated inorganic materials design with generative AI agents](https://www.sciencedirect.com/science/article/pii/S2666386425006186) 与 [Composable Crystals](https://arxiv.org/abs/2605.14769) | 前者公开从 LLM 提议组成到扩散恢复结构的拆分流程。后者引入专门组成生成器和候选迭代 | 先组成后结构不能支撑独立创新。A 必须用同一个组成生成器隔离拓扑残差的实际训练收益 |
| [组成和结构在形成能预测中的原始比较](https://arxiv.org/abs/2001.10591) | 比较组分及结构特征的形成能预测和稳定性辨别 | 这是组成基线与结构增量的直接对照参照，未核实它实现本轮的周期图条件残差扩散。给定组成后残差与原属性的可逆性本身没有新信息 |
| [Composable Diffusion Models](https://arxiv.org/abs/2206.01714) | 组合扩散条件 | 多属性组合已有前例。此处需要额外证明分阶段双属性作用超过固定引导及简单阶段调度 |
| [Guidance in a Limited Interval](https://arxiv.org/abs/2404.07724) 与 [Stage-wise Dynamics of CFG](https://arxiv.org/abs/2509.22007) | 用分段或时间变化的引导改善质量和多样性 | B 的冻结阶段差异属于机制诊断。即便存在，也仍需要超过简单时序对照 |
| [Adaptive Diffusion Guidance via Stochastic Optimal Control](https://arxiv.org/abs/2505.19367) | 按时刻、状态、类别选择引导权重 | 状态时间依赖是已有设计空间，P198 只识别是否存在端点可利用的控制信号 |
| [Input Perturbation](https://proceedings.mlr.press/v202/ning23a.html)、[Multi-Step Denoising Scheduled Sampling](https://ojs.aaai.org/index.php/AAAI/article/view/28267) 与 [Correction Training](https://arxiv.org/abs/2610.14136) | 随机输入扰动、多步自生成训练、把基座实际中间输出作为校正输入 | C 面临最近工作重叠。可能的增量必须来自周期通道的可验证部分图和对非可逆吸收状态的正确监督，单纯混入 rollout 状态不足 |

【由数据推断】当前三条路线都需要超出现成层次化生成、时间调度或 exposure bias 修复的实证增量。材料形成能与带隙的标签和评估口径以本地快照为准，文献中各自的任务规模与收益未被借作本实验指标。
