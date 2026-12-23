# P210 文献与原创性边界

访问日期为 2026-12-04。结论以原始论文和作者仓库为限。

| 路线 | 直接核查的先例 | DDCG 所需的独立增量 |
|---|---|---|
| 晶体生成结果反馈到组成提议 | Composable Crystals §3.2 生成局部 VQ 概念组合，先把组合解码为晶体并检查 V.S.U.N.，用通过样本训练组成扩散，再条件生成。作者公开筛选及微调入口 | 两阶段加下游质量反馈已有实质先例。需证明冻结同一拓扑后，从真实重复结果预测双属性窗口与该方法的增量。 [原文](https://arxiv.org/html/2605.14769v1#S3.SS2) · [筛选代码](https://github.com/liun-online/Compositional_Crystal_Generation/blob/main/VII_filter_vsun_compo.py) |
| 化学计量与属性建模 | Crystal Composition Transformer 用展开元素序列及填空模型生成化学计量。CrabNet 用元素及计量做仅组成属性预测 | 按元素编码及用 Transformer 预测属性已有基础。对完整下游成功的概率增量仍须打过组成回归、近邻。 [CCT 原文](https://onlinelibrary.wiley.com/doi/full/10.1002/advs.202304305) · [CCT 代码](https://github.com/usccolumbia/blmm) · [CrabNet 原文](https://www.nature.com/articles/s41524-021-00545-1) · [CrabNet 代码](https://github.com/anthony-wang/CrabNet) |
| 属性条件与多属性奖励 | MatterGen 对原子类型、坐标与晶胞扩散并按目标条件微调。MatInvent 用完成晶体的真实调用或代理奖励，加奖励权重、经验重放和多样性保护选择与更新 | 本轮冻结结构生成和验证器。奖励加权训练本身属于既有方法。 [MatterGen](https://www.nature.com/articles/s41586-025-08628-5) · [代码](https://github.com/microsoft/mattergen) · [MatInvent](https://www.nature.com/articles/s42256-026-01334-5) · [发布](https://github.com/schwallergroup/matinvent/releases) |
| Hurdle 与混合密度 | Mullahy 讨论点质量与后续条件分布的 hurdle 构造。Bishop 提出由网络预测混合密度参数。多任务概率建模已普遍显式拟合协方差 | \(P(R)P(W\mid R)\) 是概率乘法。非负物理带隙和单独的负代理读出支路保留原评价，属于必要建模选择。真正增量需由联合和独立边缘、是否使用结构成功头的实验确定。 [Hurdle 原文](https://doi.org/10.1016/0304-4076(86)90002-3) · [MDN 原始技术报告](https://research.aston.ac.uk/en/publications/mixture-density-networks/) · [不确定性多任务原例](https://www.nature.com/articles/s41524-025-01811-2) |
| 价值与概率重加权 | FUDGE 的未来判别器用部分序列预测属性并修正下一个 Token 概率。RAD 按单向奖励模型调节解码。Reward-weighted Regression 用回报加权更新策略。分布强化学习建模回报分布 | 公式 \(pV^\beta\)、用回报训练、以及建模分布都有先例。将整个完整候选池重加权与在生成前缀中利用独立监督是不同实验。 [FUDGE](https://aclanthology.org/2021.naacl-main.276/) · [作者代码](https://github.com/yangkevin2/naacl-2021-fudge-controlled-generation) · [RAD 原文](https://openreview.net/forum?id=I13VHLJjLO) · [奖励加权回归](https://pure.mpg.de/pubman/item/item_1790444_3/component/file_3075658/ICML-2007-Peters.pdf) · [分布价值原文](https://proceedings.mlr.press/v70/bellemare17a.html) |
| 联合属性引导 | Composable Diffusion Models 按条件预测组合生成分布。MatterGPT 已在原始任务上联合条件形成能与带隙 | 属性拼接、模型乘积或采样调整不构成新机制。要固定拓扑、预算和候选池，判断连续联合分布相对直接成功率的效用。 [Composable Diffusion](https://arxiv.org/abs/2206.01714) · [MatterGPT](https://arxiv.org/abs/2408.07608) |

【无法核查】此次核查未定位到完全相同的化学计量、冻结周期图、P96 合理率头和冻结双属性容差积分组合。缺少完全相同的论文不足以证明原创。若联合模型不能超越 V3 独立边缘或 V2 在生成中的表现，写作范围应限于所做比较、局部信号和失败条件。
