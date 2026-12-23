# P368 相关工作与新增量

访问日期 2026-12-09。核对公开原文与项目实际源码。相关工作用于确定机制边界和对照。

| 方向 | 已有方法覆盖 | 本轮新增机制及消融 | 能写出的边界 |
|---|---|---|---|
| A | XGrammar 用下推自动机及上下文局部 mask 缓存。XGrammar-2 加入跨语法规约复用。 | 本轮把 C2 的覆盖位图、相位和未完成端点编码在一个 64-bit 字。合法性状态与原始周期边事件分开验证。B0–B5 覆盖状态压缩、向量化、缓存和组合。 | 词表范围内保持 C2 转移与完整边标签。组合未胜 SIMD。原生终态验证依赖完整图。 |
| B | SciPy L-BFGS-B 支持数值差分与停止预算。1.16 加入 workers。既有 P6 和 D01 给出项目内强对照。 | FP64 按原顺序计算和归并每个扰动，区分优化器的联合 f/g 与真实 F 物化。新 B11 按单扰动估计工作数组大小切连续块，保留原序及回执。用 B6 全批隔离块调度的作用。 | 旧保留队列支持有序批加速。B11 的额外贡献按预写的内存和墙钟护栏评估。局部工作数组、进程 RSS 和求解器精确语义分别报告。 |
| C | Clarke 等人的 CEGAR 由假反例细化抽象与模型检查。P290 I04 已利用原生终态见证修复。 | 根据周期图终态允许的有限近邻，按仍未消解的子句和改动位置排序，由原生终态检查。对照固定最新位置、随机和历史见证。 | 只做三个末端边的单图像字段修改。在四个旧失败上观察到端点差，尚缺完整预算优势证据。 |
| D | BPE 学习统计子词。GraphRNN 把图生成拆成节点和边的自回归决策。 | 可逆三元周期边事件沿用 C2 原 token 状态。测试按已知原子数选择 PEAR 或近压缩 BPE，每请求只选一套权重。 | 代理质量、真实预算与不同训练种子是继续条件。公开方法与内部 P159-S 的字段消融仍需作为对照。 |
| E | Diverse Beam Search 在解码过程中优化候选差异。项目 P166 的旧 Pareto 使用离线端点评价。 | 在线 Beam 在相同 C2 支持上按累计概率和未覆盖节点保留 Pareto 候选，与普通 Beam 和 IID 在实机上对照。 | 两组成实机结果外推有限。固定池 Oracle 只约束该池。 |

公开来源

- XGrammar 的局部与全状态 token 检查、mask 缓存与推理重叠见论文 Fig. 1 和 §3.1。 [MLSys 2025 原文](https://proceedings.mlsys.org/paper_files/paper/2025/file/5c20ca4b0b20b0bd2f1d839dc605e70f-Paper-Conference.pdf)
- XGrammar-2 的 TagDispatch 与跨语法缓存见作者发布说明。 [MLC 原文](https://blog.mlc.ai/2026/05/04/xgrammar-2-fast-customizable-structured-generation)
- maxfun、数值差分和 workers 版本见 SciPy API。实机 1.15.3 的 approx_derivative 签名未提供 workers，独立阶段继续使用冻结版本。 [SciPy 1.16 L-BFGS-B](https://docs.scipy.org/doc/scipy-1.16.0/reference/optimize.minimize-lbfgsb.html)
- CEGAR 的假反例与抽象细化见原始论文。 [Clarke et al.](https://www.cs.cmu.edu/~emc/papers/Papers%20In%20Refereed%20Journals/Counterexample-guided%20abstraction%20refinement.pdf)
- BPE、图序列自回归与分组多样性 Beam 分别有明确先例。 [Sennrich et al.](https://aclanthology.org/P16-1162/) · [GraphRNN](https://proceedings.mlr.press/v80/you18a.html) · [Diverse Beam Search](https://arxiv.org/abs/1610.02424)
- B2 的请求状态与迭代级调度应与现有 serving 算法比较。 [Orca](https://www.usenix.org/conference/osdi22/presentation/yu)

仓库里的更近参照见 [历史增量地图](P370_Reopened_Directions.csv)。这里的定向核查不足以排除文献中存在等价实现。
