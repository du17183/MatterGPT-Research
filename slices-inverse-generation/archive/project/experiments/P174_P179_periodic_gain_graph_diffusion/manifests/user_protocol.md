# P174–P179：PGD-Diff 周期增益图约束离散扩散生成算法探索

## Periodic Gain-Graph Constrained Discrete Diffusion

### 面向 SLICES / MatterGPT 的非自回归周期晶体生成算法研究

---

# 一、总体研究目标

当前硕士论文：

《基于深度学习的材料逆向生成研究》

学科方向：计算机科学与技术。

项目根目录：

@PROJECT_ROOT@/

已经确定的第一创新点：

**A1/C2：基于动态周期拓扑状态的 SLICES 自回归约束解码算法。**

当前完整生成系统：

**MLE + C2 + D4。**

其中：

- C2：动态端点引用、合法 Token 集合、结构闭合预算和 EOS 约束。
- D4：质量约束下的 MaxMin 多样性选择和质量排序回退。

第二创新点目前尚未确定。

本阶段提出一个新的研究候选：

**PGD-Diff：Periodic Gain-Graph Constrained Discrete Diffusion。**

中文：

**基于周期增益图约束的离散扩散生成算法。**

核心研究思路：

不再按照 SLICES 序列顺序逐 Token 生成，而是直接对周期增益图进行离散扩散和反向去噪，通过周期图特有的一致性机制和结构约束投影，生成合法周期晶体图。

本轮研究不是简单地将 DiGress 应用到晶体数据上。

必须回答：

1. 周期增益图是否存在普通离散图扩散没有解决的表示问题？
2. Gauge 变换和周期环路增益应该如何处理？
3. 普通图离散扩散为什么不能直接生成合法周期晶体图？
4. 能否构造具有正确概率含义的周期图去噪过程？
5. 周期结构约束投影是否有独立算法价值？
6. 并行图去噪是否能够获得实际生成质量或计算收益？
7. 相比 MatterGPT+C2，是否值得作为第二个独立算法创新点？

本阶段允许最终 STOP。

不允许因为已经提出 PGD-Diff，就预设它一定具有原创性。

---

# 二、历史成果冻结与查重

首先读取 P0–P173 全部历史成果。

重点目录：

@PROJECT_ROOT@/experiments/

必须读取：

- P109–P110：边序变化、结构等价与自由生成。
- P111–P119：C2、D4、PRA、K2。
- P120–P134：周期几何和周期图规约。
- P141–P146：属性条件学习与数据问题。
- P147–P153：十方向算法探索。
- P154–P158：主动学习、周期事件 Transformer。
- P159：PEAR。
- P159-S：近等压缩率 BPE、字段预测消融。
- P160–P166：周期图同构、约束回溯、图文法等。
- P167–P173：形式化方法、测试时计算、结构级概率校准。

## 2.1 必须避免的重复

| 历史工作 | 本轮必须区分的内容 |
|---|---|
| N07 / PEAR | 固定周期边事件自回归生成 |
| N10 GFlowNet | 普通生成路径概率校正 |
| N11 | 周期图同构与规范增量生成 |
| N12 | 普通约束回溯 |
| N15 | 周期图文法与 Motif 压缩 |
| N17 | Pareto 候选搜索 |
| S01 | 周期图等价类边缘似然 |
| S02 | 结构状态与序列化联合概率 |
| S03 | 结构级概率校准 |
| F03 | C2 合法状态抽象 |

本轮研究对象必须是：

**周期增益图上的非自回归离散扩散过程及其周期结构一致性算法。**

不能将普通 DiGress、普通图扩散、普通约束投影直接改名为 PGD-Diff。

## 2.2 冻结成果

以下完全冻结：

- 原始 C2。
- 原始 D4。
- 原始 MatterGPT。
- 原始 PEAR。
- 原始结构重建流程。
- 历史属性代理模型。
- 历史结构等价判断。
- 历史数据划分。
- P146 的 160 个 Final 组成。

旧 Final 不读取、不解封、不参与模型选择。

新算法必须独立于原 C2 成立。

C2 只作为最终序列化和兼容性验证工具。

不得把 C2 原有的约束贡献重复归因给 PGD-Diff。

---

# 三、P174：文献查新与研究问题认证

本阶段不训练模型。

首先确认该方向是否存在真正独立的研究空间。

## 3.1 重点研究文献

检索 2021–2026 年相关论文和官方源码。

### 离散图扩散

- DiGress。
- Discrete Denoising Diffusion for Graph Generation。
- GraphGDP。
- 离散扩散的 absorbing-state corruption。
- Categorical Diffusion。
- Graph Transformer Denoising。

### 晶体生成

- CDVAE。
- DiffCSP。
- DiffCSP++。
- CrystalFlow。
- MatterGen。
- WyckoffDiff。
- CrystaLLMGen。
- 其他晶体图或周期结构生成模型。

### 约束扩散

- NSPSG。
- Hard-Constrained Graph Generation。
- Discrete Projection Diffusion。
- Constraint-aware Graph Diffusion。
- Projection-based Discrete Generative Models。

### 周期增益图

- Gain Graph。
- Voltage Graph。
- Periodic Graph。
- Periodic Network Representation。
- Quotient Graph。
- Periodic Graph Isomorphism。
- Integer Gain Labels。
- Cycle Gain Invariants。
- Gauge Transformations。
- Smith Normal Form。

必须查阅原始论文。

不得只依据论文摘要判断机制。

对每篇重要论文记录：

1. 论文标题。
2. 作者。
3. 年份。
4. 会议或期刊。
5. DOI/arXiv。
6. 官方代码。
7. 输入表示。
8. 正向扩散机制。
9. 反向去噪机制。
10. 约束机制。
11. 生成质量。
12. 计算效率。
13. 与 PGD-Diff 的差异。

## 3.2 特别检查

必须回答：

1. DiGress 是否已经支持带整数边标签的周期图？
2. WyckoffDiff 是否已经覆盖本项目需要的周期拓扑生成问题？
3. NSPSG 是否已经解决了离散图扩散与硬约束投影的组合问题？
4. 已有方法是否处理了 Gauge 等价？
5. 是否已经有人直接在周期增益图空间开展离散扩散？
6. 是否存在周期图环路增益约束的专门生成模型？
7. 普通离散扩散是否能够通过简单适配解决当前问题？
8. PGD-Diff 需要增加什么独立算法机制？

如果已经存在实质相同的方法：

不得将其作为新创新点。

应进一步寻找真正未解决的问题，或者停止该方向。

## 3.3 研究问题正式定义

本阶段必须形成：

- P174_Literature_Review.md
- P174_Prior_Art_Comparison.csv
- P174_Research_Problem.md
- P174_Novelty_Boundary.md

明确写出：

**PGD-Diff 与普通 DiGress、晶体扩散和约束图扩散的具体算法差异。**

---

# 四、P175：周期增益图数学定义与数据认证

这是整个方向最重要的前置阶段。

周期图表示错误，后续所有扩散实验都没有意义。

## 4.1 周期增益图定义

将周期晶体表示为：

\[
G=(V,E,\gamma)
\]

其中：

- \(V\)：原子节点集合。
- \(E\)：周期边集合。
- \(\gamma:E\rightarrow\mathbb Z^3\)：整数周期平移标签。

有向边：

\[
e=(u,v,\mathbf n)
\]

其中：

\[
\mathbf n=(n_x,n_y,n_z)
\]

代表周期平移关系。

对于有向边表示，应根据真实 SLICES 语义处理反向边：

\[
\gamma(v,u)=-\gamma(u,v)
\]

不能直接假设数据中的边记录方式与上述表示完全一致。

必须从原始源码和数据格式核实。

## 4.2 Gauge 变换

为每个顶点分配整数位移：

\[
\phi:V\rightarrow\mathbb Z^3
\]

采用统一约定后，Gauge 变换可表示为：

\[
\gamma'(u,v)
=
\gamma(u,v)+\phi(u)-\phi(v)
\]

具体正负号必须与项目已有 P123–P124 规范保持一致。

这代表改变商图中各节点所选取的周期参考代表。

必须验证：

Gauge 变换前后表达的是同一个周期网络。

不能将 Gauge 变换错误地理解为任意改变周期边标签。

## 4.3 周期环路增益

对于闭合有向路径：

\[
C=(v_0,v_1,\ldots,v_k=v_0)
\]

定义：

\[
\Gamma(C)
=
\sum_{i=0}^{k-1}\gamma(v_i,v_{i+1})
\]

在正确 Gauge 变换下：

\[
\Gamma'(C)=\Gamma(C)
\]

因为顶点位移项沿闭合路径抵消。

这意味着：

**周期环路增益是 Gauge 不变量。**

但是必须特别注意：

周期环路增益不要求全部为零。

非零环路增益正是周期网络表达晶格平移的重要信息。

禁止将周期图错误地约束成普通有限图。

## 4.4 周期秩

对于图中全部独立环路增益，建立整数矩阵：

\[
M=
\begin{bmatrix}
\Gamma(C_1)^T\\
\Gamma(C_2)^T\\
\vdots
\end{bmatrix}
\]

计算：

\[
r=\operatorname{rank}_{\mathbb Q}(M)
\]

其中：

\[
r\in\{0,1,2,3\}
\]

代表周期平移张成空间的维度。

必须从真实数据统计周期秩分布。

不能默认全部周期图的周期秩都是 3。

不能为了方便扩散建模而强制全部结构满足满秩。

## 4.5 整数子群与 Smith Normal Form

研究周期环路增益生成的整数子群。

使用 Smith Normal Form 分析：

- 周期增益矩阵。
- 整数子群的秩。
- 不变因子。
- 不同周期表示之间的关系。

但必须明确：

Smith Normal Form 是重要的整数结构不变量。

它不能单独作为完整周期图同构判定。

不得将 SNF 相同直接解释为两个周期图完全等价。

## 4.6 两类变换必须分开

Gauge 变换：

\[
\gamma'=\gamma+\phi(u)-\phi(v)
\]

晶格基变换：

\[
\gamma'=U\gamma
\]

其中：

\[
U\in GL(3,\mathbb Z)
\]

两者是不同的数学操作。

必须分别审计。

不能将所有整数标签变化都视为 Gauge 等价。

## 4.7 真实数据审计

优先读取已认证的：

- 24,324 条真实训练结构。
- P109–P124 周期标签认证结果。
- P123/P124 Gauge 规约。
- P125 之后的结构记录。
- P159 的周期事件表示。

统计：

1. 节点数分布。
2. 周期边数分布。
3. 多重边比例。
4. 自镜像边比例。
5. 周期标签取值范围。
6. 周期秩分布。
7. 环路增益数量。
8. 周期图连通性。
9. 不同组成下的周期图规模。
10. 周期增益子群分布。

必须保留完整周期多重边。

不得将同一端点对的不同周期镜像压成单条普通边。

## 4.8 数据身份认证

必须建立：

- 结构身份。
- 周期图等价类。
- 组成身份。
- 周期标签规约版本。
- 数据来源。
- 训练/验证/测试身份。

同一周期图的等价表示不能跨训练和测试集合。

P146 的 160 个 Final 继续封存。

## 4.9 P175 放行条件

必须满足：

- 周期图编码正确。
- 反向边关系正确。
- Gauge 变换正确。
- 周期环路增益计算正确。
- 周期秩计算正确。
- 多重边正确。
- 数据身份通过。
- 与历史 P123/P124 结果一致。

如果数学定义无法与真实 SLICES 一致：

立即 STOP。

输出：

- P175_Periodic_Gain_Graph_Definition.md
- P175_Gauge_Transformation_Results.csv
- P175_Cycle_Gain_Invariants.csv
- P175_Periodic_Rank_Distribution.csv
- P175_Smith_Normal_Form_Analysis.md
- P175_Data_Identity_Audit.md
- P175_GO_STOP_Decision.md

---

# 五、P176：PGD-Diff 算法设计与 CPU 正确性原型

本阶段确定具体模型表示和扩散机制。

不得直接使用一个普通图扩散模型，然后添加一个周期标签 Embedding，就宣称完成创新。

## 5.1 基础生成任务

优先从最可控的任务开始：

**固定组成、固定原子数量条件下的周期图拓扑生成。**

输入：

- 原子元素集合。
- 原子数量。
- 可选组成条件。

输出：

- 周期节点。
- 周期边。
- 整数平移标签。
- 完整周期增益图。

第一阶段不强制加入形成能和带隙条件。

原因：

P146 已经发现同组成属性监督不足。

本阶段首先证明结构生成机制。

如果结构生成通过，再考虑双属性条件扩展。

不启动新的大规模 DFT。

## 5.2 图表示选择

必须先比较两种方案。

### 方案 A：周期边事件集合

每个事件：

\[
e_i=(u_i,v_i,\mathbf n_i)
\]

表示：

- 起点。
- 终点。
- 周期平移。

使用最大事件槽位：

\[
M_{\max}
\]

每个槽位包含：

- NULL。
- MASK。
- 有效周期边事件。

优点：

能够直接表示多重周期边。

需要解决：

- 事件槽位排列不变性。
- 重复事件。
- 事件数量预测。
- 节点置换。
- 反向边关系。

可以使用集合模型和匹配损失。

### 方案 B：周期边存在性张量

对于有限节点数和有限周期标签范围：

\[
X_{u,v,\mathbf n}\in\{0,1\}
\]

表示对应周期边是否存在。

优点：

可以避免事件槽位任意排列。

缺点：

- 周期标签维度可能很大。
- 稀疏性可能严重。
- 多重边语义需要核实。
- 大规模图的张量规模可能不可接受。

### 方案选择

必须根据真实数据：

- 节点数量。
- 周期标签范围。
- 边数量。
- 多重边比例。
- 事件密度。

决定使用哪一种。

不得在没有比较的情况下直接选择更容易实现的方案。

## 5.3 节点置换不变性

周期图节点编号本身不一定具有物理意义。

模型必须处理节点置换。

比较：

- 节点规范编号。
- 同元素节点置换增强。
- Permutation-equivariant Graph Transformer。
- Set Transformer。
- 其他具有正确置换行为的模型。

如果节点身份固定来自组成列表，仍需要检查同元素节点的置换影响。

不能将节点编号变化当成新的物理结构。

## 5.4 周期标签表示

必须比较：

A. 有限类别 Embedding。

B. 三维整数向量 Embedding。

C. 整数向量与周期环路特征联合表示。

D. 其他有明确数学依据的表示。

如果使用有限类别词表：

必须处理词表之外的标签。

不能通过静默截断或裁剪整数平移标签解决 OOV。

如果使用整数 Embedding：

必须检查不同整数标签之间的表示能力。

## 5.5 Gauge-aware 建模

这是本方向最重要的候选机制。

研究两个方案。

### 方案 A：Gauge 数据增强

对训练周期图随机采样顶点整数位移：

\[
\phi_v\in\mathbb Z^3
\]

构造：

\[
\gamma'(u,v)
=
\gamma(u,v)+\phi_u-\phi_v
\]

使用同一个模型学习 Gauge 等价图。

如果模型输出边标签分布，训练时应检查反变换后的预测是否一致。

候选损失：

\[
L_{\mathrm{gauge}}
=
D\left(
p_\theta(X_t|G),
p_\theta(X_t|\mathcal G_\phi(G))
\right)
\]

具体比较对象和概率变换必须严格定义。

不能只对原始 logits 直接计算 KL，而忽略 Gauge 变换导致的事件重新排列。

### 方案 B：Gauge-equivariant Denoising

研究模型是否能够直接满足：

\[
f_\theta(\mathcal G_\phi(X_t))
=
\mathcal G_\phi(f_\theta(X_t))
\]

即输入经过 Gauge 变换后，预测结果也按照相同变换变化。

这比普通随机增强具有更明确的算法约束。

### 数值范围问题

Gauge 变换可能让整数标签超出历史有限词表。

禁止直接截断或裁剪。

必须选择：

- 可处理整数标签的连续嵌入。
- 合法的动态整数支持。
- 经过证明的规范化表示。
- 其他能够保留周期语义的表示。

如果无法处理 Gauge 变换后的标签范围：

明确限制研究域，并报告覆盖比例。

不得将有限增强结果宣称为完整 Gauge 不变性。

## 5.6 周期环路增益建模

研究是否需要将：

- 原始周期边标签。
- 周期环路增益。
- 周期秩。
- 整数子群特征。

作为联合条件输入。

必须注意：

周期环路增益具有 Gauge 不变性。

但独立选择一棵生成树所得到的基本环路集合可能依赖生成树。

不能将某一棵树产生的基本环路坐标误认为唯一规范表示。

可以比较：

- 固定生成树。
- 多树增强。
- Gauge 变换增强。
- 整数子群不变量。
- 周期环路特征。

只保留具有实际收益的机制。

## 5.7 离散扩散正向过程

首先建立标准 categorical diffusion 基线。

优先使用 absorbing MASK 扩散：

\[
q(X_t|X_{t-1})
\]

逐渐将周期图事件字段替换为 MASK。

也可以比较 uniform categorical corruption。

根据任务设计：

- 节点类型噪声。
- 边存在性噪声。
- 端点噪声。
- 周期标签噪声。
- NULL/事件状态噪声。

不同字段可以有不同噪声日程。

但是必须给出明确的概率转移矩阵。

不能将普通随机扰动直接称为离散扩散。

## 5.8 正向噪声的 Gauge 正确性

必须检查：

Gauge 变换与噪声过程是否具有一致关系。

如果噪声在 Gauge 变换后不具有对应分布：

模型可能学习到表示伪影。

需要比较：

- 普通 categorical corruption。
- Gauge augmentation。
- Gauge-consistent corruption。
- 周期不变量感知 corruption。

如果不能建立数学上合理的正向过程：

不要宣称该过程具有 Gauge 等变性。

## 5.9 反向去噪模型

使用 Graph Transformer 或其他适合周期图集合的网络。

模型预测：

\[
p_\theta(X_{t-1}|X_t,c)
\]

研究：

- 节点和边联合去噪。
- 端点联合预测。
- 周期标签预测。
- 事件数量恢复。
- 多重边预测。
- 周期结构一致性。

优先使用参数规模合理的模型。

不要求直接训练大型 Transformer。

## 5.10 周期约束投影

定义：

\[
X^*=
\arg\max_{X\in\mathcal C_{\mathrm{periodic}}}
S_\theta(X|X_t,c)
\]

其中：

\[
S_\theta
\]

由模型预测概率或经过定义的结构评分构成。

\[
\mathcal C_{\mathrm{periodic}}
\]

为周期图合法约束集合。

必须根据真实数据确定约束。

候选约束：

1. 节点数量保持。
2. 元素组成保持。
3. 端点属于合法节点。
4. 周期标签属于可支持范围。
5. 反向边表示正确。
6. 多重边语义正确。
7. 自镜像边语义正确。
8. 不存在数据协议禁止的事件。
9. 边数量处于合理支持域。
10. 连通性约束仅在任务定义要求时使用。
11. 周期秩约束仅在有明确目标时使用。
12. Gauge 规范化不能改变周期图语义。

特别强调：

**不能将所有周期环路增益强制为零。**

不能强制所有周期图周期秩为 3。

不能将不同周期镜像边合并。

不能将 Gauge 规范化误认为结构删除。

## 5.11 投影算法

比较：

- 直接接受去噪结果。
- 最终一步投影。
- 每个反向扩散步骤投影。
- 周期环路一致性投影。
- CP-SAT/整数优化投影。
- 小规模精确 MAP 投影。
- 大规模近似投影。

投影目标必须与模型概率一致。

如果投影只是在多个候选中选择得分最高的合法图：

明确它属于约束 MAP 投影。

如果需要改变生成分布：

明确报告变化。

不能宣称投影前后概率分布相同。

## 5.12 投影成本

必须记录：

- 求解变量数量。
- 约束数量。
- 求解时间。
- 内存。
- Optimality Gap。
- 超时率。
- 投影成功率。
- 投影前后图距离。

如果投影器耗费的时间超过其节省的生成成本：

STOP。

## 5.13 小规模正确性实验

构造可精确枚举的小周期图。

测试：

- 正向扩散概率。
- 反向预测归一化。
- Gauge 变换。
- 周期环路增益。
- 多重边。
- 自镜像边。
- 周期秩。
- 投影正确性。
- 约束求解器最优性。

对于可枚举状态空间，直接计算精确概率。

不能只通过随机生成结果判断概率算法正确。

## 5.14 P176 放行门

必须满足：

- 图表示正确。
- 周期标签正确。
- Gauge 变换正确。
- 周期环路增益正确。
- 多重边正确。
- 噪声转移矩阵明确。
- 反向去噪概率定义明确。
- 投影器具有正确性测试。
- 小图精确概率验证通过。

未通过：

不启动 GPU。

输出：

- P176_Gain_Graph_Representation.md
- P176_Discrete_Diffusion_Definition.md
- P176_Gauge_Equivariance_Results.csv
- P176_Cycle_Gain_Consistency.csv
- P176_Projection_Correctness.md
- P176_Exact_Enumeration_Results.csv
- P176_CPU_Pilot_Results.md
- P176_GO_STOP_Decision.md

---

# 六、P177：PGD-Diff 真实模型训练

只有 P174–P176 全部通过后，才允许执行。

## 6.1 数据集

优先使用已认证的 24,324 条真实结构。

实际可用数量必须根据新图表示重新核验。

不得假设全部历史记录均能直接用于训练。

### 数据划分

按周期图等价类划分：

- Train。
- Validation。
- Discovery Test。

保证：

- 等价周期图不跨数据集。
- 结构重复不跨数据集。
- 规范化后的周期图身份一致。
- 不存在标签泄漏。

同时建立两类测试：

A. 已见组成、未见周期图。

B. 未见组成。

分别评价。

不要把同一组成下不同结构的数量当成完全独立样本。

P146 的 160 个 Final 组成继续封存。

## 6.2 生成任务

第一阶段：

固定组成条件下的周期图生成。

输入：

- 原子元素集合。
- 原子数量。
- 组成条件。

输出：

- 完整周期增益图。

第一阶段不强制属性条件。

如果周期图生成模型通过基础质量门，再研究属性条件扩展。

## 6.3 训练模型

至少建立以下实验臂：

| 编号 | 方法 |
|---|---|
| D0 | 普通 DiGress 周期图适配基线 |
| D1 | 周期增益标签感知离散扩散 |
| D2 | D1 + Gauge 数据增强 |
| D3 | D1 + Gauge-equivariant 机制 |
| D4 | D1 + 周期环路增益感知 |
| D5 | D1 + 最终周期约束投影 |
| D6 | 完整 PGD-Diff |

如果 D2 和 D3 在数学定义上不能同时成立或实际机制重复，按实际情况简化。

不能为了凑齐七个实验臂而运行没有意义的模型。

## 6.4 训练公平性

所有扩散模型：

- 相同训练结构集合。
- 相同数据划分。
- 相同模型规模范围。
- 相近参数量。
- 相同计算预算。
- 相同噪声步数定义。
- 相同训练曝光。
- 相同优化器选择规则。

与 MatterGPT+C2 比较时：

同时报告：

- 等候选数量。
- 等模型计算量。
- 等端到端时间。

不能因为扩散模型使用更多反向去噪步骤，就只比较单步模型前向耗时。

## 6.5 训练 Seed

发现性训练优先使用至少两个独立 Seed。

如果预算不足：

先运行一个小规模 Pilot。

但不能将一个 Seed 解释为跨训练 Seed 复现。

训练日志：

- Training Loss。
- Validation Loss。
- 周期图合法率。
- 周期标签预测准确率。
- 多重边准确率。
- Gauge 一致性。
- 周期环路增益一致性。
- 结构生成成功率。
- 训练 FLOPs。
- GPU·h。

保存：

- 初始 Checkpoint。
- 早期 Checkpoint。
- 中期 Checkpoint。
- 验证选中 Checkpoint。
- 预算上限 Checkpoint。

不能只使用最终训练步的权重。

## 6.6 训练预算

初始总预算上限：

**24 GPU·h。**

建议：

| 任务 | GPU 预算 |
|---|---:|
| 普通周期图离散扩散基线 | 5 GPU·h |
| 周期增益图表示模型 | 5 GPU·h |
| Gauge-aware 模型 | 5 GPU·h |
| 周期投影模型 | 5 GPU·h |
| 关键消融和必要补训 | 4 GPU·h |
| 合计 | 24 GPU·h |

这是上限，不要求全部使用。

如果前置门失败：

不得启动后续 GPU 训练。

如果模型明显尚未收敛：

标记 BUDGET_LIMITED。

不能通过极短训练后的质量差异直接宣布 STOP。

优先使用 compute-1、compute-2 等实际空闲 GPU。

不得抢占其他正式项目。

## 6.7 P177 交付

- P177_Training_Configuration.md
- P177_Model_Architecture.md
- P177_Training_Curves.csv
- P177_Seed_Comparison.csv
- P177_Periodic_Graph_Denoising_Results.csv
- P177_Gauge_Consistency_Results.csv
- P177_Cycle_Gain_Results.csv
- P177_Compute_Cost.md
- P177_GO_STOP_Decision.md

---

# 七、P178：独立生成与实际收益验证

这是 PGD-Diff 能否成为第二创新点的关键阶段。

## 7.1 强基线

至少比较：

B0：MatterGPT+MLE+C2。

B1：MatterGPT+C2+D4。

B2：普通 DiGress 周期图适配。

B3：周期增益图扩散。

B4：Gauge-aware 周期扩散。

B5：周期增益图扩散 + 周期约束投影。

B6：完整 PGD-Diff。

实际无法实现的对照标记 NOT_RUN。

不得将未训练的模型作为公平强基线。

## 7.2 生成目标

使用未参与训练和模型选择的 Discovery Test 目标。

建议根据功效分析选择 64–128 个目标。

如果目标数量不足：

如实报告。

不要读取 P146 的 Final。

对于每个目标：

- 输入固定组成。
- 生成 8 个候选。
- 保留所有失败结果。
- D4 选择 3 个输出槽位。

如果某种模型无法直接执行 D4：

明确报告不可比原因。

不得为了让扩散模型获得优势而改变候选数量。

## 7.3 结构合法性

统计：

- 节点合法率。
- 周期边合法率。
- 反向边一致率。
- 周期标签合法率。
- 多重边正确率。
- Gauge 等价正确率。
- 周期环路增益一致率。
- 周期秩分布。
- SLICES 序列化成功率。
- C2 验证通过率。

C2 只作为最终序列化兼容性验证工具。

不能声称 C2 在扩散反向过程中直接控制了模型。

## 7.4 CIF 重建

使用冻结 P96 流程。

统计：

- CIF 重建成功率。
- 几何合理率。
- 重建耗时。
- 失败原因。
- 合格结构数量。

不得因为 PGD-Diff 输出的是图而省略完整几何重建成本。

## 7.5 结构质量

报告：

- 合理 CIF 率。
- 唯一有效结构率。
- 新结构比例。
- 同组成结构距离。
- 周期图等价类数量。
- 周期环路增益分布。
- 周期秩分布。
- 结构多样性。

属性指标：

如果使用冻结代理模型，则单独标记代理评价。

没有经过验证的属性条件，不得宣称模型已经完成双属性逆向控制。

不启动新的大规模 DFT。

## 7.6 结构分布真实性

离散扩散可能生成很多合法但分布异常的图。

必须比较：

- 节点度分布。
- 周期边数量分布。
- 多重边比例。
- 自镜像边比例。
- 周期标签分布。
- 环路增益分布。
- 周期秩分布。
- 整数子群不变量。
- 连通分量。
- 结构新颖性。

使用适当的分布距离和统计检验。

不能只报告合法率。

## 7.7 计算效率

比较：

- 反向去噪步数。
- 模型前向次数。
- 单结构生成耗时。
- 图约束投影耗时。
- C2 序列化耗时。
- CPU CIF 重建耗时。
- 属性评价耗时。
- 完整端到端耗时。

同时报告：

- 每分钟合理 CIF。
- 每分钟唯一有效 CIF。
- 每分钟合格唯一 CIF。
- 每个合格唯一 CIF 的计算成本。

与 MatterGPT 自回归生成比较时：

必须计入全部扩散步数。

不能仅因为每一步预测多个边，就宣称扩散推理更快。

## 7.8 公平计算预算

分别建立：

A. 相同候选数量。

B. 相同模型计算 FLOPs。

C. 相同端到端墙钟预算。

三个口径分别报告。

如果 PGD-Diff 在相同候选数下质量更高，但计算量明显更大，应明确这是质量—成本权衡，而不是计算效率改善。

如果 PGD-Diff 在相同 FLOPs 下产生更多合格唯一结构，则具有更强的算法收益证据。

## 7.9 质量护栏

建议：

- 合理 CIF 率下降不超过 2pp。
- 唯一有效结构率下降不超过 2pp。
- 结构多样性相对下降不超过 5%。
- 周期图正确性必须通过。
- Gauge 一致性必须通过。

如使用属性代理：

- 联合属性代理命中率下降不超过 2pp。

全部质量门槛在正式实验前锁定。

不能看到结果后调整。

## 7.10 P178 输出

- P178_Independent_Generation_Results.csv
- P178_Periodic_Graph_Validity.csv
- P178_Gauge_Invariance_Results.csv
- P178_Cycle_Gain_Distribution.csv
- P178_Crystal_Reconstruction_Results.csv
- P178_Quality_Comparison.csv
- P178_Compute_Efficiency.csv
- P178_Pareto_Analysis.md
- P178_GO_STOP_Decision.md

---

# 八、P179：最终算法创新点裁决

## 8.1 两道独立放行门

### Gate 1：独立算法机制

必须证明：

PGD-Diff 不只是普通 DiGress 的周期标签适配。

至少需要证明一个新增机制具有独立价值：

- Gauge-aware corruption。
- Gauge-equivariant denoising。
- 周期环路增益感知。
- 周期结构约束投影。
- 其他经数学论证的新机制。

通过消融确认。

### Gate 2：实际系统收益

必须在相同计算预算下：

- 改善合法周期图生成。
- 或改善合理 CIF 产出。
- 或改善合格唯一结构产出。
- 或降低相同质量下的生成计算成本。

仅仅训练 Loss 更低，不构成成功。

仅仅生成更多周期图，不构成成功。

仅仅实现并行去噪，不构成成功。

## 8.2 结果状态

GO：

独立算法增量和实际收益均通过。

CONDITIONAL_GO：

机制有正向证据，但质量或统计功效仍不足。

STOP：

普通离散扩散已经能够达到相同效果，新增周期机制没有独立收益。

DATA_BLOCKED：

数据无法正确映射到周期增益图。

IMPLEMENTATION_BLOCKED：

Gauge 或扩散概率机制不正确。

BUDGET_LIMITED：

训练未达到合理预算。

INCONCLUSIVE：

现有证据不足以明确判断。

NOT_RUN：

未执行。

## 8.3 P179 必须明确回答

1. 周期增益图表示是否正确？
2. Gauge 变换是否处理正确？
3. 周期环路增益是否得到保留？
4. 是否正确处理周期秩？
5. 是否保留多重边？
6. 普通 DiGress 是否已经足够？
7. Gauge-aware 机制是否有独立收益？
8. 周期投影是否具有独立收益？
9. 周期投影是否显著增加计算成本？
10. PGD-Diff 能否生成合法 SLICES？
11. C2 兼容性是否通过？
12. CIF 重建成功率如何？
13. 结构多样性是否改善？
14. 是否存在结构分布偏差？
15. 相同 FLOPs 下，是否超过 MatterGPT+C2？
16. 相同端到端时间下，是否获得更多合格唯一 CIF？
17. 是否具备独立计算机算法贡献？
18. 是否值得开展正式三 Seed 确认？

---

# 九、算法原创性审查

P179 必须建立：

- P179_Literature_Novelty_Audit.md
- P179_Prior_Art_Comparison.csv
- P179_Claim_Evidence_Matrix.md

重点判断：

### 可能成立的贡献

1. 面向周期增益图的离散扩散状态表示。
2. Gauge 变换一致的扩散过程。
3. 周期环路增益感知去噪机制。
4. 面向周期拓扑的约束 MAP 投影。
5. 多重周期边条件下的结构级生成算法。

### 不足以单独成立的贡献

1. 将 DiGress 应用于晶体数据。
2. 给普通 Graph Transformer 增加周期标签 Embedding。
3. 普通离散扩散加普通 SMT。
4. 普通随机边序增强。
5. 普通节点置换增强。
6. 普通周期图去重。
7. 将 C2 接在扩散输出后面。
8. 使用 D4 选择最终候选。

必须明确新增算法机制和现有工作的区别。

不允许仅通过更换模型名称宣称原创。

---

# 十、资源与执行安排

本阶段建议 GPU 总预算上限：

**24 GPU·h。**

分配：

| 阶段 | GPU 预算 |
|---|---:|
| P174 文献审计 | 0 |
| P175 数学与数据认证 | 0 |
| P176 CPU 原型 | 0 |
| P177 模型训练 | 18 |
| P178 独立生成和效率测试 | 6 |
| P179 综合裁决 | 0 |
| 合计 | 24 |

预算仅为上限。

如果 P174–P176 不通过，不允许启动 GPU。

如果 P177 发现模型仍明显学习且预算不足：

标记 BUDGET_LIMITED。

不能因为短训练结果差就直接 STOP。

## 10.1 GPU 资源

优先检查：

- compute-1。
- compute-2。
- 其他真正空闲的合适 GPU。

不得抢占其他正式项目。

没有 H20 时：

可以进行 CPU 数据处理、精确小图验证和模型准备。

不得将其他设备结果冒充 H20。

## 10.2 CPU 资源

P96 重建可能成为主要瓶颈。

提前估算：

- 生成目标数量。
- 候选数量。
- 单结构重建耗时。
- 总 CPU worker 时间。
- 共享存储压力。

不得无限扩大 CPU 重建任务。

---

# 十一、实验目录

建立：

@PROJECT_ROOT@/experiments/P174_P179_periodic_gain_graph_diffusion/

子目录：

P174_literature_and_research_gap/

P175_periodic_gain_graph_mathematics/

P176_discrete_diffusion_and_projection/

P177_model_training/

P178_independent_generation/

P179_final_decision/

每个阶段保留：

- Historical_Audit.md
- Literature_Review.md
- Mathematical_Definition.md
- Algorithm_Design.md
- Experiment_Protocol.md
- Data_Manifest.csv
- Unit_Test_Results.csv
- Training_Configuration.json
- Training_Curves.csv
- Generation_Results.csv
- Strong_Baseline_Comparison.csv
- Ablation_Results.md
- Compute_Cost.md
- GO_STOP_Decision.md
- SHA256SUMS

所有源代码、权重、原始周期图、生成事件、CIF、失败案例和日志必须归档。

不得覆盖 P0–P173 历史成果。

---

# 十二、最终交付

生成：

1. P179_README.md

2. P179_Literature_Novelty_Audit.md

3. P179_Prior_Art_Comparison.csv

4. P179_Periodic_Gain_Graph_Definition.md

5. P179_Gauge_Transformation_Proof.md

6. P179_Cycle_Gain_Invariant_Analysis.md

7. P179_Periodic_Rank_Analysis.md

8. P179_Discrete_Diffusion_Formulation.md

9. P179_Gauge_Aware_Denoising_Results.csv

10. P179_Periodic_Projection_Results.csv

11. P179_Exact_Enumeration_Results.csv

12. P179_Training_Curves.csv

13. P179_Independent_Generation_Results.csv

14. P179_Periodic_Graph_Validity.csv

15. P179_Crystal_Reconstruction_Results.csv

16. P179_Quality_Comparison.csv

17. P179_Compute_Efficiency.csv

18. P179_Ablation_Results.md

19. P179_Compute_Cost_Summary.md

20. P179_Claim_Evidence_Matrix.md

21. P179_GO_STOP_Decision.md

22. P179_Optional_Formal_Confirmation_Protocol.md

23. SHA256SUMS

---

# 十三、立即执行

现在启动 P174–P179。

第一步：

完整读取 P0–P173 历史成果，建立周期图扩散方向的查重登记表。

第二步：

检索普通离散图扩散、晶体离散扩散、Gauge 图、周期增益图和约束投影的原始论文及官方源码。

第三步：

从已认证数据中建立周期增益图。

严格核对 P123/P124 的 Gauge 规约。

第四步：

验证周期环路增益、周期秩、Smith Normal Form 和多重边语义。

第五步：

构建普通离散扩散基线及周期增益图感知扩散原型。

第六步：

完成小型精确状态空间的概率正确性与投影测试。

第七步：

只有 P174–P176 全部通过后，才开展真实 GPU 训练。

第八步：

比较普通 DiGress、周期增益图扩散、Gauge-aware 模型及约束投影的独立贡献。

第九步：

在独立组成队列中完成结构生成、CIF 重建和计算效率评价。

第十步：

执行 P179 最终裁决。

不需要逐阶段等待人工确认。

某个方向失败时，继续其他互不依赖的工作。

以下情况暂停：

- 周期图定义与原始 SLICES 不一致。
- Gauge 变换错误。
- 周期环路增益被错误清零。
- 多重边丢失。
- 数据身份无法认证。
- 发现算法与已有方法实质重复。
- 正向扩散概率不正确。
- 投影器无法验证。
- GPU 资源冲突。
- 需要超过 24 GPU·h。
- 需要解封旧 Final。
- 需要新增大规模 DFT。

**本轮最终目标不是证明离散扩散一定比 MatterGPT 好，而是验证：周期增益图是否存在普通离散扩散无法充分处理的结构建模问题，以及能否通过 Gauge-aware 去噪和周期约束投影，形成具有独立算法增量和实际生成收益的新方法。**

如果普通 DiGress 已经能够达到相同结果，就停止 PGD-Diff，不强行包装创新点。