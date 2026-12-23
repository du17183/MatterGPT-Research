# N16 周期图小接口分解

访问时间 2026-12-03。这里记录最接近的机制及代码查证边界。

- Karypis、Kumar，METIS multilevel k-way partitioning，JPDC 1998。通用图分割以缩并和细化减小切边，目标与生成时保留周期接口结合后不同。附官方源码。 [Karypis、Kumar，METIS multilevel k-way partitioning，JPDC 1998](https://www.cs.albany.edu/~petko/classes/FALL14/csi660/papers/3_metis.pdf)。[源码或核查入口](https://github.com/KarypisLab/METIS)。

- Gildea、Satta、Peng，Ordered Tree Decomposition for HRG Rule Extraction，Computational Linguistics 2019。分解与层次化文法已有直接先例，应用为 AMR 等文本语义图。现有周期接口覆盖是增量检验。代码状态未核实。 [Gildea、Satta、Peng，Ordered Tree Decomposition for HRG Rule Extraction，Computational Linguistics 2019](https://aclanthology.org/J19-2005/)。[源码或核查入口](https://aclanthology.org/J19-2005/)。
