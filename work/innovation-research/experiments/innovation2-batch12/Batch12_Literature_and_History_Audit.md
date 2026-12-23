# Batch12-A　论文和源码查重

2026-12-14。结论为 **M3 与历史 STOP 目标重合**。决定依据是历史实现、数据语义和对照实验均可核验。没有以找到相似标题作为停止依据。新低资源设置的效果仍未知。

## 查过的文献

| 原文 | 已有机制及本轮边界 |
|---|---|
| [GRAN，NeurIPS 2019，§2.3，式 10](https://arxiv.org/pdf/1910.00760) | 在避免相同邻接编码重复计数的有限顺序集合上累加概率，给出完整图似然的下界。这是与 M3 最接近的公开数学先例之一。 |
| [Order Matters，ICML 2021](https://proceedings.mlr.press/v139/chen21j.html) 与 [JMLR 2023 扩展](https://jmlr.org/papers/v24/22-0337.html) | 图生成的顺序是潜变量。学习顺序后验并考虑多种序列对图概率的影响。M3 没有训练排序后验或估计未抽中的质量。 |
| [Randomized SMILES，2019](https://doi.org/10.1186/s13321-019-0393-0) | 分子图可以用多种字符串呈现。随机增强训练、事后累加所见字符串的概率，与训练中直接对概率和求导分别比较。 |
| [SLICES 原文，2023](https://www.nature.com/articles/s41467-023-42870-7) 与 [SLICES 代码](https://github.com/xiaohang007/SLICES) | 以带平移的周期图表达晶体。具体随机增强按本机冻结 v4.0.2 的 src/slices/core.py 第 755–803 行核实。原子重排须同步更新端点，边携带平移共同重排，端点翻转时平移反号。逐项实现细节来自代码。 |
| [MatterGPT，2024](https://arxiv.org/abs/2408.07608) | SLICES 条件自回归基线。本批直接调用本机原始双塔模型类，未换用其他网络。 |
| [PARD，2024](https://arxiv.org/abs/2402.03687) | 块生成与块内置换不变建模，属于生成分解的变化，与对预先选好的字符串求和有区别。 |
| [Learning-Order Autoregressive Models，2025](https://arxiv.org/abs/2503.05979) | 学习概率生成次序，使用变分目标。本轮固定表示集没有相应后验模块。 |
| [Mat2Seq，2025](https://arxiv.org/abs/2503.00152) 与 [SLICES-PLUS，2025](https://www.sciencedirect.com/science/article/pii/S026412752500276X) | 前者从不变分词入手，后者显式利用晶体对称性。都应与概率聚合区分。 |
| [SimSon，2025](https://academic.oup.com/bioinformatics/article/41/5/btaf275/8127203) | 由等价分子字符串构造对比学习正例，重点是表示学习和性质预测。不能直接推到晶体实际交付。 |
| [Same Graph, Different Likelihoods，2026 预印本](https://arxiv.org/abs/2604.05613) | 同一图不同排列下的概率差异与校准，支持独立报告表示敏感性。 |
| [What to randomize matters，2026 预印本](https://arxiv.org/abs/2610.38835) | 低数据分子生成中拆开增强量、随机化对象与表示。支持同时匹配独立结构数量、有效 Token 和训练计算量。 |

以上为针对性查新。外部论文用于界定优先权和对照，未复现其整套基准。SLICES 出版社全文在本次检索中未能直接读取，随机化细节以冻结实现为证。2026 预印本按其发布版本引用。

## 本地历史覆盖

[扫描代码](src/history.py) 建立了 [14,726 个文件的散列](data/history_files.csv) 和 [994 条关键词上下文](data/history_hits.csv)。包括 156 个 P 归档目录和 92 个本地研究目录，覆盖可见 Q01、Q07–Q10、W01–49 及 11 批共 220 个主实现。Q02–06 无独立执行记录。按源码、报告、提案和协议扫描，跳过名为 official_repositories、third_party、venv 等的目录以及运行池与二进制，其他路径可能仍含工具依赖。历史文件缺失处不推定已执行。关键词索引用于定位，以下关键项再读原码及数值文件。

| 记录 | 与本轮对应关系 |
|---|---|
| P20、P29、P103、P104 | 等价视图对比、随机化、重新排序与 REVA。P104 三训练种子重排 NLL 差减小，实际合理唯一率 86.67%→86.33%。M1 有直接先例。 |
| [P62](../../archive/project/experiments/P62_serialization_marginal_likelihood/reports/P62_final_decision.md) | 同样计算两个经过认证的字符串概率。单种子局部 GO 保留。 |
| [P63](../../archive/project/experiments/P63_eml_multiseed_mechanism_attribution/reports/P63_final_decision.md) | A1、A2、A5 分别覆盖重复单序、平均 MLE、标准两视图边缘化。A3 动态硬选择与 A4 固定优胜专门分离历史主导视图效应。三种子复验 STOP。 |
| [P105](../../archive/project/experiments/P105_equivalence_class_marginal_likelihood/reports/P105_algorithmic_novelty_assessment.md) | 复核温度 1 下的梯度等价和完整类估计的支持缺口。明确有限求和已由 P63 覆盖。 |
| [P251–255](../../archive/project/experiments/P251_P255_eaml_gco_discovery/P255_final_decision/P255_GO_STOP_Decision.md) | 认证前三个边事件的三循环轨道。P252 直接比较重复原序 E6、随机视图 E1、均值 E2、精确和 E3、硬选择 E7。E3 此处为历史训练臂名称，与物理链 E3 相互独立。已训练且完成真实生成。 |
| Q08、Q09 | 试图估计类频率和可部署模式，均未放行相应训练。类均衡给不同图分配权重，M3 在同一图的若干字符串之间分配梯度。 |
| W04、W07–W20 及后续分支 | 改推理时原子声明、首边或采样概率。M3 在训练端聚合整串，机制有别。 |
| [Batch05-I07](../innovation2-batch05/I07/algorithm.py)、P20 | R-Drop 对同一输入施加扰动和对称 KL。周期边重排后的同一时间步一般具有不同语义。直接逐位对齐没有依据，M4 未放行。 |

P63 的已训练起点和 P252 的局部轨道、可训练参数范围与拟议从零训练不同。新数据能回答以往没有直接测过的规模问题，但没有改变“整串打分、有限集合求和、按后验反传”这一学习机制。按本次禁止更名重做已停止候选的条款，到此终止该候选。具体数值核验见[目标核验](Batch12_Graph_Likelihood_Theory.md)和[端点评价](Batch12_End_to_End_Evaluation.md)。
