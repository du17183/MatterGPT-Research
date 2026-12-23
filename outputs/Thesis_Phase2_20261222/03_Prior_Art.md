# 同类工作与新颖性审查
2026-12-22。按问题、可复用机制、最小反例三个层次审查。此为有针对性的公开文献核查，未声称穷尽所有相关发表或完成学术查重。以下链接对应公开论断，性能结论只用本项目对照。网页文档版本与本机实验版本分开。

## B3 需要正面回应的已有工作

|通用技术与原始来源|与本项目相交处|仍需项目自己证明的部分|
|---|---|---|
|并行拟牛顿求值，[Gerber 与 Furrer，The R Journal，2019](https://journal.r-project.org/articles/RJ-2019-030/)|利用同一数值梯度内独立的目标调用。L-BFGS-B 的并行评价已有先例|周期几何中哪些运算能跨行组织，哪些必须逐项保留。没有发明新的拟牛顿更新|
|[SciPy 优化教程，含 vectorized_maplike 示例](https://docs.scipy.org/doc/scipy/tutorial/optimize.html) 与 [L-BFGS-B 参数说明](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-lbfgsb.html)|数值差分可接收 map-like callable，向量化回调可堆叠扰动点。数值求导可超过 maxfun|需对比可复用的批回调，单比多进程 workers 不足。T 使用同核，Q 进一步替换归约，严格模式共享父端包装|
|[NumPy 顺序累计](https://numpy.org/doc/stable/reference/generated/numpy.ufunc.accumulate.html)、[求和说明](https://numpy.org/doc/2.2/reference/generated/numpy.sum.html)、[浮点幂](https://numpy.org/doc/2.2/reference/generated/numpy.float_power.html)|数组求和可能采用部分成对求和。逐项累计和浮点幂均是现成原语|只换平方在本机复现目标是实测事实，不是 NumPy 的位级兼容承诺。必须公开 Q，不能把 N 写成向量化的上限|
|[Ahrens、Demmel、Nguyen，ACM TOMS，2020](https://doi.org/10.1145/3389360) 与 [ReproBLAS](https://bebop.cs.berkeley.edu/reproblas/)|可复现归约已有成熟算法，关注对数据分区或并行调度的稳健性|B3 面向既有标量参考的逐步舍入。即使新累加器精度更好也可能不复现旧值。未实测 ReproBLAS，不宣称优于它|
|[Intel 外循环向量化说明](https://www.intel.com/content/www/us/en/developer/articles/technical/outer-loop-vectorization.html) 与 [JAX vmap](https://docs.jax.dev/en/latest/_autosummary/jax.vmap.html)|将独立样本放到外层维度已有通用实现|跨行可换序、行内有序是具体依赖划分。B3 的 C 代码没有被证明实现跨行并行加速，不能将数组形状等同于实际 SIMD|
|[Baydin 等，JMLR，自动微分综述](https://www.jmlr.org/beta/papers/v18/17-468.html) 与 [SciPy least_squares](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html)|自动微分及显式 Jacobian 可以绕开逐点差商。TRF 支持边界与 Jacobian|允许更换优化轨迹时，必须比较速度、目标及结构偏离。P351 与 N14 已有反证，不能只选择慢的串行路径|

本地实现核对到 P348/P352 的批几何、P401 的核接口、P403 的整组预算、W46 的对象复用、W47 的 MapExact、反向求和与标量几何，以及 N14 的 TRF 失败回退。Q 保留原几何，故它替代的是专用逐行 C 归约器。把 Q、K 的小幅耗时差归给 C 归约实现整体是合理的，把它归给新的差分原理证据不足。

## C2 需要正面回应的已有工作

|先例|已有能力|本论文可保留的边界|
|---|---|---|
|[Xiao 等，Nature Communications，2023](https://pubmed.ncbi.nlm.nih.gov/37919277/) 与 [Chen 等，MatterGPT](https://arxiv.org/abs/2408.07608)|晶体字符串及条件自回归模型提供任务和系统基础|不把表示、基础网络或逆变换归入新贡献。P116 使用形成能单连续条件|
|[PICARD，EMNLP 2021](https://aclanthology.org/2021.emnlp-main.779/) 与 [Geng 等，EMNLP 2023](https://aclanthology.org/2023.emnlp-main.674/)|按前缀增量解析、输入相关语法、采样前过滤都已有研究|已声明 n 可直接限定可用整数。贡献需展示覆盖集合变化怎样在相同字段、相同余量下改变动作|
|[GraphAF，2020](https://arxiv.org/abs/2001.09382) 与 [SELFIES 综述及实现，2023](https://pubs.rsc.org/en/content/articlehtml/2023/dd/d3dd00044c)|结构生成时的语义有效性已有图模型以及表示层设计|C2 在冻结 SLICES 表示上实施端点与覆盖限制，未提供全部晶体合法性保证|
|[NeuroLogic A*esque，2021 预印本](https://arxiv.org/abs/2112.08726) 与 [Collura 等，2026 年 8 月预印本](https://arxiv.org/abs/2608.28229)|受约束解码已有前瞻搜索。后者考虑有限预算下到文法接受状态的距离|不能把长度感知前瞻称为首创。C2 给出覆盖抽象下的常数时间计数式，不需运行下推自动机。二者目标定义不同，未做相对速度比较|

近邻检索包含 SLICES/crystal 与 constrained decoding、node coverage、budget lookahead、periodic graph、parallel finite differences、vectorized map、reproducible reduction、TRF 和 automatic differentiation。最严格的反证来自本机可执行的较简单对照，检索没有找到同名算法也不增加原创性。

## 与历史裁决的关系

P351/P352 已将早期有序批次 B6 判为工程改进，当时的 B3 名字另指着色。P406 在与串行和既有数值协议的比较上形成正面证据。W46 严格协议未过 5%，专项 GO 的含义是建议提交应用改进评议。Phase 2 对普通库替代性作了更强检验，不重写任何旧决策。以上工作均无法独立证明满足某校的学术认定。
