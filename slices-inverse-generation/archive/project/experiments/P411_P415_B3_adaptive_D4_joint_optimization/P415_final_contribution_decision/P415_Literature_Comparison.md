# 文献对照与实现增量

核查日期 2026-12-10。相关方法提供理论或工程先例。本轮的实证问题是部分完成时看不见三维质量，以及固定算力下重建、代理和选择联合计费。

| 原始来源 | 方法覆盖 | 与本轮的关系 |
| --- | --- | --- |
| Khuller、Moss 与 Naor，1999，[The budgeted maximum coverage problem](https://www.sciencedirect.com/science/article/pii/S0020019099000319/pdf) | 已给成本下的集合覆盖，分析预算内近似保证 | 已完成候选的几何和属性才可见。全池 D4 的最高质量锚点和回退会变化。这里的 Oracle 是事后小规模枚举 |
| Golovin 与 Krause，2011，[Adaptive Submodularity](https://arxiv.org/abs/1003.3967) | 观测结果后序列取样，在自适应次模条件下分析贪心 | 使用相似的信息流。D4 替换锚点及回退可能降低当前距离，未证明自适应次模性 |
| Russell 与 Zilberstein，1991，[Composing Real-Time Systems](https://ijcai.org/proceedings/1991/32) | Anytime 方法的计算时间与解质量组合 | 本轮用候选级停止和真实 CPU 服务重放建立质量/期限曲线。截止仍在途的候选不计完成 |
| Chaloner 与 Verdinelli，1995，[Bayesian Experimental Design](https://doi.org/10.1214/ss/1177009939) | 基于决策效用的贝叶斯试验设计 | R9 用已知状态的轻量启发评分。未求解完整的后验最优策略 |
| Snoek、Larochelle 与 Adams，2012，[Practical Bayesian Optimization of Machine Learning Algorithms](https://proceedings.neurips.cc/paper_files/paper/2012/hash/05311655a15b75fab86956663e1819cd-Abstract.html) | 考虑黑盒试验耗时的概率优化 | 本轮只调度固定八个候选。在线比较保留属性、多样性和唯一性护栏 |
| Li 等，2018，[Hyperband](https://jmlr.org/papers/v18/16-558.html) | 通过早停分配超参数试验的计算资源 | 这里在完整 P96 候选之间分配算力。已启动的 B3 继续遵守其求解合同 |
| Kulesza 与 Taskar，2012，[Determinantal Point Processes for Machine Learning](https://arxiv.org/abs/1207.6083) | 多样化子集建模与选择 | 本轮固定 D4 MaxMin。让决策在三维距离可见以前决定是否支付生成端点的成本，是不同的观测问题 |
| Demmel、Ahrens 与 Nguyen，2016，[Efficient Reproducible Floating Point Summation and BLAS](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2016/EECS-2016-121.html) | 可复现浮点归约方法 | B3 的已有合同针对冻结 P96 的目标与串行顺序。外层候选策略不改变这个数值证明范围 |

该组合有明确的可检验机制，不过它在本轮数据中未通过多样性护栏。文献差异、工程正确性与论文贡献的效应证据分开报告。
