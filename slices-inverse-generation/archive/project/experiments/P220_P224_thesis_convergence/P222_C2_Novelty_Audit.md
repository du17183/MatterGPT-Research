# C2 原创性与形式化边界

**结论。** C2 具备范围明确的计算机硕士算法主章资格。核心是用已声明节点、边生成阶段、覆盖位图和剩余 Token 预算共同计算在线可用词域。P115 与 P116 独立结构目标支持整策略。D4 有独立的同池选择收益，建议放系统与附录。

## 可写的状态与复杂度

取 (s=(p,h,n,C,u,v,E))。(p) 为头、节点声明、第一/第二端点、平移、完成边界或终止等阶段。(C) 为被完整边覆盖的节点集合，(E) 记录带周期标签的边，重复计数与图审计使用它。可寻址端点只允许 (0\ldots n-1)，原词表最多 20 个节点。每次完成 (u,v,t) 三元组后更新 (C\gets C\cup\{u,v\})。令 (m=n-|C|)，一条完整边最多新覆盖两个节点，所以剩余边 Token 至少 (B(m)=3\lceil\max(m,0)/2\rceil)。首端点是乐观下界，第二端点与平移时能扣除本边实际新增覆盖数。实现中的余量**没有另给 EOS 留一个 Token**。在完整边状态且覆盖完成才允许自然 EOS。空支持与到长度上限保留失败。得 (q(v|s,r)\propto p(v|x_{<t})\mathbf{1}[v\in A(s,r)])，再按冻结温度与采样截断处理。覆盖仅是必要条件，不能推出连通、周期秩、晶格可实现或力学稳定。

位集在 n≤20 的一字情况下，合法集合每步 (O(V+n))，生产中合法索引排序给 (O(V\log V+n)) 保守上界，不含 Transformer。状态 (O(n+L))、LRU 上界 (O(MV))，可复用的阈值区间减少重复 mask 构造，不消除每步词表遮罩。较长解码可能抵消局部优化。[状态与转移:60](@PROJECT_ROOT@/p15_20261122/src/constraints.py:60) · [合法域:32](@PROJECT_ROOT@/experiments/P30_constrained_curriculum/src/mask30.py:32) · [P118 复杂度](@PROJECT_ROOT@/experiments/P118_ablation_complexity/P118_C2_Complexity_Analysis.md)

## 相关工作与证据

- 原始 SLICES 已表示原子、商图连接及周期平移，SLI2Cry 负责几何恢复。MatterGPT 已有属性条件自回归。C2 增加的是生成状态上的可寻址与覆盖预算控制，不是新的 SLICES 表示或 Transformer。[SLICES 表示与重构](https://www.nature.com/articles/s41467-023-42870-7) · [SLICES 官方源码](https://github.com/xiaohang007/SLICES) · [MatterGPT Methods](https://assets-eu.researchsquare.com/files/rs-7463697/v1_covered_6f3e0a08-dc9a-4ce8-a0ac-975b74d6eac7.pdf?c=1757059093)
- PICARD 在解码时增量解析并过滤非法 Token，Geng 等已有输入依赖文法。ASAp 的 Grammar-Aligned Decoding 按可接受完整续写的概率质量重加权，指出局部掩码一般不等于全序列条件分布。C2 是周期图词域和必要下界的具体设计，不具有 ASAp 的全序列条件分布性质。[PICARD §3](https://aclanthology.org/2021.emnlp-main.779/) · [GCD §3](https://aclanthology.org/2023.emnlp-main.674/) · [ASAp §2.3](https://arxiv.org/html/2405.21047v2)
- GraphRNN 已按已生成图做节点和边的顺序生成；JT-VAE 描述图有效性的分步构造。与这类工作相比，C2 限定在带整数平移的 SLICES 端点及固定 Token 预算。本次核查没有定位到完全同一规则的已公开实现，不能推出全球首创。[GraphRNN §2](https://proceedings.mlr.press/v80/you18a.html) · [JT-VAE §3](https://proceedings.mlr.press/v80/jin18a.html)

P115/P116 先报告 C2 vs C0 固定组成、固定权重、原始候选合理 CIF 的 +16.59/+20.67pp。外部未见组成指审计训练覆盖内的新组成，仍提供组成输入，未见元素不 “零样本”。D4 与 D2 对比时使用同一 C2 池，独立辨认选择层贡献。P16 区分了部分 EOS、上限和联合词法块，闭合预算与动态端点净贡献没有被静态语法等预算对照完全隔离。已有 C2 资料支持整策略，若要声称对任意通用语法约束有额外净收益，需先做静态相同词类对照。文献访问 2026-12-05。
