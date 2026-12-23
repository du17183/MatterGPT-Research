# P120–P121：Second Innovation Discovery & Algorithm Feasibility Study

## 面向 SLICES 周期商图到连续晶体几何重建的计算机算法创新探索

### 一、研究背景与总体目标

当前硕士论文题目：

《基于深度学习的材料逆向生成研究》

第一项研究贡献已经确定：

**A1/C2：基于动态拓扑状态约束的 SLICES 自回归生成方法。**

核心机制：
- 周期拓扑状态维护。
- 动态端点引用。
- 合法 Token 集合。
- 结构闭合预算。
- 动态 EOS 控制。

第一创新点保持冻结，不再进行新的大规模算法探索。

当前第二创新点尚未确定。

之前的研究主要集中在：
- E1/E3 确定性几何回归。
- 几何优化和重建。
- GFN-FF。
- L-BFGS-B。
- M3GNet/MatterSim 等结构精化。
- AMFR 自适应重建。
- D4 质量约束候选选择。

现阶段需要重新定义第二个计算机算法研究问题。

**核心研究问题：给定 SLICES 解码得到的周期商图，如何高效、准确、可靠地恢复连续晶体几何？**

将离散拓扑表示记为：

Q = (V, E, T)

其中：
- V：原子节点及元素种类。
- E：周期图边。
- T：周期边对应的整数平移标签。

连续几何输出：

(F, G)

其中：
- F：原子分数坐标，属于周期环面。
- G：晶胞度量矩阵，满足对称正定约束。

采用行向量坐标约定时：

r = fH

G = H Hᵀ

其中 H 是晶胞矩阵。

研究重点：

1. 商图能否唯一确定几何？
2. 同一商图是否可能对应多个非等价几何？
3. 如何建立周期几何的正确表示和损失函数？
4. 如何利用深度学习从离散拓扑生成连续几何？
5. 如何保证生成结果满足拓扑和物理约束？
6. 如何判断快速重建结果是否可靠？
7. 如何在相同重建质量下减少传统几何优化成本？

本阶段不预先指定最终算法。

必须从计算机科学和机器学习角度开展研究，而不是单纯修改材料参数或优化材料物理模型。

---

# 二、必须审计的历史工程与实验

首先审计现有 SLICES 几何重建项目。

重点检查：

1. 原始 SLI2Cry 实现。
2. E1 确定性几何回归。
3. E3 几何重建改进。
4. GFN-FF 初始化与优化。
5. L-BFGS-B 几何优化。
6. M3GNet/MatterSim 结构精化。
7. AMFR 自适应重建。
8. C1、C3、C4 等几何验证或图表示实验。
9. G1 双视图一致性。
10. F1 离散扩散。
11. 所有历史数据集和 Checkpoint。

搜索实际代码目录，不得仅根据历史报告推测实现。

重点恢复：

- E1/E3 模型结构。
- 输入特征。
- 输出表示。
- 损失函数。
- 数据划分。
- 训练 Seed。
- 评价指标。
- 模型权重。
- 训练日志。
- 推理脚本。
- 失败样本。
- 重建耗时。

AMFR 历史结果必须复核：

- 自适应重建与完整流程的耗时。
- 质量合格数量。
- 失败原因。
- 不同预算设置的质量变化。

如果历史结果表明缩短优化预算会显著降低重建成功率，必须将其作为新方法的基线限制，而不是忽略。

输出：

P120_Historical_Implementation_Audit.md

P120_Model_Inventory.csv

P120_Dataset_Inventory.csv

P120_Failure_Case_Analysis.md

---

# 三、方向 A：商图条件多模态几何生成

优先级：最高。

研究领域：
- Conditional Generative Models。
- Flow Matching。
- Diffusion Models。
- Probabilistic Modeling。
- Geometric Deep Learning。

## A.1 研究假设

传统确定性回归：

Q → (F,G)

只输出一个几何解。

但同一个周期商图可能对应多个非等价的连续几何。

研究：

p(F,G | Q)

即在固定周期商图条件下学习连续几何的条件概率分布。

重点不是简单提高坐标回归精度，而是研究多模态几何分布建模。

## A.2 几何表示

原子周期坐标：

F ∈ (T³)^N

不能直接使用普通欧氏坐标 MSE。

必须考虑：

- 周期边界。
- 原点平移。
- 原子置换。
- 商图自同构。

研究环面距离：

d_T(x,y) = min_{k∈Z}|x-y+k|

扩展到三维坐标。

晶胞度量：

G ∈ SPD(3)

研究：
- Cholesky 参数化。
- Log-Euclidean SPD 表示。
- 其他保持正定性的连续参数化。

不能简单将六个晶胞参数当成没有约束的六维普通向量。

还需要处理：
- 晶胞基变换。
- GL(3,Z) 整数幺模变换。
- 周期边标签同步变换。
- 结构对称性。

## A.3 算法方案

至少比较：

A0：原始 SLI2Cry。

A1：E1/E3 确定性回归。

A2：Mixture Density Network。

A3：Conditional VAE。

A4：Conditional Normalizing Flow。

A5：Conditional Flow Matching。

A6：Rectified Flow。

优先使用成熟、稳定的开源实现作为基线。

不要一开始同时开发六种新模型。

先使用相同的数据划分、编码器和评价协议比较确定性回归、概率回归和 CFM。

## A.4 模型架构候选

条件编码器：
- Periodic GNN。
- Equivariant GNN。
- Graph Transformer。
- SLICES Token Transformer。

几何生成器：
- Conditional Flow Matching。
- Joint Torus + SPD Flow。
- 多分支几何生成网络。

重点审计周期坐标和晶胞度量之间的联合建模方式。

## A.5 核心实验

先验证同一规范化商图是否对应多个非等价几何。

如果多模态现象成立，再开展生成实验。

评价：

- Top-1 结构匹配成功率。
- Oracle Top-k 结构覆盖率。
- 实际 MLIP 选择后的 Top-k 成功率。
- 周期坐标误差。
- 晶胞度量误差。
- 结构 RMSD。
- 结构等价匹配率。
- 几何有效率。
- 弛豫收敛率。
- 生成耗时。

Oracle Top-k 与实际可部署选择结果必须分开报告。

## A.6 停止条件

如果规范化商图对应的非等价几何数量极少，且多模态生成没有显著优于确定性回归，停止将多模态生成作为核心创新点。

---

# 四、方向 B：选择性预测与 Conformal Risk Control

优先级：高。

研究领域：
- Selective Prediction。
- Conformal Prediction。
- Statistical Learning。
- Reliable Machine Learning。

## B.1 研究假设

快速几何生成模型不可能保证每个样本都可靠。

与其让所有结构都进入完整优化，不如建立一个风险可控的快速重建系统。

对于输入 Q 和预测几何 X：

构造风险评分：

r(Q,X)

例如：
- 周期边长一致性。
- 几何异常程度。
- 预测不确定性。
- 多模型分歧。
- 结构匹配可信度。
- MLIP 初始力。
- 端点和配位几何一致性。

定义接受规则：

Accept(Q,X) = 1[r(Q,X) ≤ τ]

其中 τ 由独立校准集确定。

## B.2 研究方法

至少比较：

B0：固定人工阈值。

B1：普通 Logistic Regression 风险分类器。

B2：MLP 风险预测器。

B3：Split Conformal Risk Control。

B4：Learn-then-Test。

B5：多指标风险控制。

研究在风险约束下最大化接受覆盖率。

注意：

Conformal 方法提供的是在适当可交换性假设下的统计风险控制，不是对每一个单独晶体的绝对保证。

## B.3 核心评价

- 接受样本数量。
- 接受覆盖率。
- 接受样本真实失败率。
- 风险控制置信区间。
- 高风险样本漏接受率。
- 回退率。
- 端到端耗时。
- 相对于完整重建流程的加速比。

必须与 AMFR 原有规则门控进行对比。

如果风险控制虽然准确，但没有减少完整几何优化调用或没有降低端到端时间，不允许宣称取得加速收益。

## B.4 停止条件

如果 B 只能改善分类准确率，却不能带来有效的快速路径接受和端到端成本收益，降低优先级。

---

# 五、方向 C：可微重建与隐式微分

优先级：中高。

研究领域：
- Differentiable Scientific Computing。
- Implicit Differentiation。
- Bilevel Optimization。
- Differentiable Optimization。

## C.1 研究假设

现有几何重建流程中存在：

生成初值 → GFN-FF → L-BFGS-B → 结构精化。

研究能否将部分优化过程纳入可微训练。

定义：

X* = argmin_X E(X,Q)

研究：

∂X*/∂θ

通过隐式微分让几何生成器能够感知优化后的结构质量。

## C.2 候选方案

C0：普通 E1/E3 回归。

C1：回归 + 固定几何优化。

C2：Unrolled Optimization。

C3：Implicit Differentiation。

C4：生成器 + 几何优化器联合训练。

先审计现有 GFN-FF、L-BFGS-B 和 MLIP 是否支持稳定的梯度计算。

## C.3 核心实验

- 优化前结构误差。
- 优化后结构误差。
- 优化收敛率。
- 反向传播稳定性。
- 梯度与有限差分一致性。
- 训练耗时。
- 推理耗时。
- 对新商图的泛化。

如果求解器不可微或隐式梯度不稳定，不得直接把数值近似当成有效算法。

## C.4 停止条件

如果隐式微分只增加训练成本，却没有改善最终重建成功率或优化成本，停止。

---

# 六、方向 D：几何 Verifier-guided Generation

优先级：中高。

研究领域：
- Verifier-guided Generation。
- Constrained Decoding。
- Search。
- Feasibility Prediction。

## D.1 研究假设

几何模型可以提前判断部分周期图状态是否容易形成合理几何。

训练 Verifier：

V(Q_t) → P(reconstructable | Q_t)

其中 Q_t 是部分生成状态。

在 C2 自回归生成过程中，Verifier 可以辅助：
- 风险评估。
- 候选分支排序。
- 提前剪枝。
- 回退决策。

## D.2 基线

D0：普通 C2。

D1：基于完整结构的几何质量分类器。

D2：FUDGE 型前缀分类器。

D3：Verifier-guided C2。

D4：Oracle Feasibility。

必须保证前缀标签来自真实完成和几何重建结果，不能使用未来信息制造训练标签。

## D.3 核心评价

- 前缀可重建性预测 AUC。
- 高风险前缀召回率。
- 误剪枝率。
- 生成有效率。
- Token 数变化。
- 重建成功率。
- 端到端计算成本。

## D.4 停止条件

如果 Verifier 只在完整几何生成后才能准确判断，而不能提前预测，则不适合用于前缀约束生成。

---

# 七、方向 E：周期图表示学习

优先级：中。

研究领域：
- Graph Representation Learning。
- Contrastive Learning。
- Self-supervised Learning。
- Discrete Diffusion。

至少审计四个候选：

E1：双视图等价一致性学习。

E2：周期边标签的指针式端点预测。

E3：反向边等价难负例对比学习。

E4：周期图离散扩散。

必须明确每个方法解决什么表示问题。

不能只替换 GNN、增加 Attention 或增加一个普通对比损失。

所有训练必须使用严格按结构等价类划分的数据，防止同一结构的不同视图泄漏。

核心评价：
- 图结构恢复。
- 周期标签预测。
- 未见图泛化。
- 几何重建下游收益。
- 参数量。
- 训练成本。

如果表示学习指标改善却不能改善下游几何重建，不作为主要创新点。

---

# 八、方向 F：对称商空间上的几何表示学习

优先级：最高之一。

研究领域：
- Geometric Deep Learning。
- Group Theory。
- Invariant Representation。
- Symmetry-aware Learning。

## F.1 研究假设

同一个晶体可以具有多种数学表示。

包括：
- 原点平移。
- 原子置换。
- 周期图自同构。
- 晶胞基变换。
- 对称等价操作。

普通坐标 MSE 可能把物理等价结构当成不同标签。

研究商空间上的几何表示和损失函数。

## F.2 研究内容

1. 周期商图自同构。
2. 节点置换不变性。
3. 原点平移不变性。
4. 整数晶胞基变换。
5. SPD 几何距离。
6. 对称性对齐后的坐标损失。

## F.3 实验对照

F0：原始 E1/E3。

F1：仅原子置换对齐。

F2：置换 + 原点平移对齐。

F3：完整周期等价对齐。

F4：对称等价损失 + Conditional Flow Matching。

## F.4 核心评价

- 原始坐标误差。
- 对称对齐后的几何误差。
- 周期结构匹配率。
- 晶胞度量误差。
- 等价视图鲁棒性。
- 新商图泛化。

特别注意：

不能简单使用晶胞参数排序或普通空间群匹配代替完整的周期晶体等价处理。

## F.5 停止条件

如果严格规范化后不存在明显的表示不一致问题，或者对齐损失不能改善几何重建，则降低优先级。

---

# 九、方向 G：拓扑—几何循环一致性学习

优先级：最高之一。

研究领域：
- Self-supervised Learning。
- Cycle Consistency。
- Graph Reconstruction。
- Inverse Problems。

## G.1 研究假设

几何生成器生成的晶体应该能够重新编码回原始周期商图。

建立：

Q → Geometry Generator → (F,G)

再建立：

(F,G) → Periodic Graph Reconstruction → Q'

要求：

Q' 与 Q 在规范化后等价。

## G.2 候选方法

G0：普通监督几何回归。

G1：增加周期图重建辅助损失。

G2：增加双向拓扑—几何一致性。

G3：可微分或软化的周期边匹配损失。

G4：多视图等价结构的循环一致性训练。

## G.3 核心问题

- 从几何重建周期邻居时如何处理截断半径？
- 如何处理数值误差？
- 如何处理边标签？
- 如何保证对称性？
- 如何避免模型通过不合理压缩结构来满足图重建损失？

必须建立独立的结构合法性检查。

不能让循环一致性损失成为模型唯一目标。

## G.4 评价

- 周期商图恢复率。
- 边标签恢复率。
- 几何结构匹配。
- 几何有效率。
- 弛豫成功率。
- 未见拓扑泛化。

---

# 十、方向 H：学习型几何优化器

优先级：高。

研究领域：
- Learning to Optimize。
- Neural Optimizer。
- GNN。
- Scientific Computing。

## H.1 研究假设

传统 L-BFGS-B 根据梯度和历史状态更新几何。

研究能否利用周期图条件训练一个学习型优化器：

X_(t+1) = X_t + f_θ(X_t,Q,∇E_t)

输出可以是：
- 坐标更新方向。
- 更新步长。
- 预条件矩阵。
- 局部修正向量。

## H.2 对照方法

H0：原始 SLI2Cry 完整优化。

H1：E1/E3 初值 + L-BFGS-B。

H2：GNN 初始化 + L-BFGS-B。

H3：学习型优化器 + GFN-FF。

H4：Unrolled Optimizer。

## H.3 核心评价

- 优化收敛率。
- 最终能量。
- 最大原子力。
- RMSD。
- 迭代次数。
- 势函数调用次数。
- 端到端耗时。

所有方法必须使用相同收敛标准。

不能仅凭迭代次数减少宣称加速。

## H.4 停止条件

如果学习型优化器没有在相同物理评价器下达到相近的最终质量，不进入正式训练。

---

# 十一、方向 I：检索增强的几何重建

优先级：中。

研究领域：
- Graph Matching。
- Retrieval-Augmented Generation。
- Non-parametric Learning。

## I.1 研究假设

给定新的 SLICES 周期商图，不一定必须完全从零生成几何。

可以先检索历史数据库中相似的周期商图。

流程：

1. 周期商图编码。
2. 图匹配。
3. 相似结构检索。
4. 原子与周期边对齐。
5. 晶胞和坐标迁移。
6. 局部几何修正。

## I.2 基线

I0：原始 SLI2Cry。

I1：随机检索。

I2：组成检索。

I3：周期商图指纹检索。

I4：图匹配 + 几何迁移 + 优化。

重点回答拓扑相似性是否真正能够预测几何相似性。

## I.3 核心评价

- Top-k 检索命中。
- 初始几何误差。
- 最终重建成功率。
- 几何优化迭代次数。
- 端到端耗时。
- 数据库覆盖率。

## I.4 停止条件

如果拓扑相似不能提供有效几何初始化收益，停止。

---

# 十二、方向 J：多保真主动几何重建

优先级：中。

研究领域：
- Active Learning。
- Bayesian Optimization。
- Multi-fidelity Optimization。
- Budgeted Decision Making。

## J.1 研究假设

不同精度的几何评价有不同成本。

建立评价层级：

L0：结构解析和几何规则。

L1：低成本几何评分。

L2：GFN-FF 或独立 MLIP。

L3：M3GNet/MatterSim 等结构精化。

L4：DFT。

研究如何根据当前不确定性和计算预算动态分配评价资源。

## J.2 对照方法

J0：所有候选使用相同完整流程。

J1：固定预算分配。

J2：仅基于预测不确定性分配。

J3：基于质量收益/计算成本分配。

J4：多目标风险感知主动评价。

## J.3 核心评价

- 重建成功率。
- 最终几何质量。
- 评价器调用次数。
- DFT/MLIP 计算成本。
- 总墙钟时间。
- 每个成功结构的平均成本。

重点检查 AMFR 历史负结果。

如果自适应调度没有降低完整流程成本，不允许作为算法贡献。

---

# 十三、统一数据审计：这是所有方向的前置门槛

在正式比较十个方向之前，必须先建立统一的数据和表示协议。

## 13.1 数据来源

审计所有已有：
- SLICES。
- CIF。
- 周期商图。
- 几何标签。
- E1/E3 训练数据。
- 验证数据。
- 测试数据。

必须检查第三方数据来源、版本和许可证。

## 13.2 同商图多几何分析

这是方向 A 最重要的前置实验。

首先对所有 SLICES 进行规范化。

建立商图等价类：

- 图节点标签。
- 周期边。
- 整数平移标签。
- 图自同构。
- 元素组成。

随后对同一规范化商图对应的 CIF 进行几何等价判断。

需要区分：

1. 原点平移造成的差异。
2. 原子排列造成的差异。
3. 晶胞基变换造成的差异。
4. 真正不同的连续几何模式。

对每个商图统计：

- CIF 数量。
- 不同几何等价类数量。
- 同一等价类的重复比例。
- 几何模式数量。
- 同组成结构分布。
- 几何多样性距离。

不能把原始 CIF 文件不同直接当成几何多模态。

## 13.3 数据泄漏

所有划分必须以结构等价类为单位。

同一晶体的：
- 不同原点表示。
- 不同原子排列。
- 不同合法序列化视图。
- 不同晶胞等价表示。

不能分散到 Train、Validation 和 Test。

建立：
- Structure-held-out Test。
- Quotient-graph-held-out Test。
- View-held-out Test。

分别评价跨结构、跨拓扑和跨等价视图泛化。

## 13.4 数据规模评估

真实统计：
- 总 CIF 数。
- 唯一晶体数。
- 唯一商图数。
- 每个商图对应的几何模式数量。
- 每个模式的样本数。
- 不同元素覆盖。
- 不同结构规模覆盖。
- 数据质量和失败率。

如果数据量不支持复杂生成模型，优先使用小模型、预训练编码器或条件概率回归。

禁止因为 CFM 代码成熟就强行采用 CFM。

---

# 十四、统一实验公平性协议

所有方向必须遵守。

1. 相同训练、验证和测试划分。
2. 相同结构等价规范化。
3. 相同周期坐标误差计算。
4. 相同晶胞度量评价。
5. 相同几何合法性检查。
6. 相同独立结构评价器。
7. 相同计算预算比较。
8. 独立测试集不参与超参数选择。
9. 多 Seed 结果必须分别报告。
10. 保留全部失败结构。

主要评价指标：

### 几何准确性

- Periodic Fractional Coordinate Error。
- Cell Metric Error。
- StructureMatcher RMSD。
- Geometry Reconstruction Success。

### 多模态能力

- Oracle Top-k Coverage。
- 实际 Top-k Selection Success。
- Mode Coverage。
- Conditional Distribution Quality。

### 物理质量

- MLIP Relaxation Convergence。
- Relaxed Energy。
- Maximum Atomic Force。
- DFT 交叉验证。

### 计算效率

- 端到端重建时间。
- 优化器调用次数。
- GPU·h。
- CPU 时间。
- 每个成功重建结构的计算成本。

所有指标必须有明确计算定义。

---

# 十五、文献查新任务

必须针对十个方向开展 2020–2026 年文献查新，并纳入必要的早期基础论文。

重点检索：

A：
- CrystalFlow。
- CrysLLMGen。
- DiffCSP++。
- CrystalGRW。
- Conditional Flow Matching。
- Torus Flow。
- SPD Manifold Generative Models。

B：
- Conformal Risk Control。
- Learn-then-Test。
- Selective Prediction。
- Learning to Defer。
- Risk-controlled scientific computing。

C：
- Implicit Differentiation。
- Differentiable Optimization。
- Bilevel Learning。
- Differentiable Molecular Geometry Optimization。

D：
- FUDGE。
- Verifier-guided Generation。
- Prefix Feasibility Prediction。
- Constrained Decoding。

E：
- Periodic Graph Representation Learning。
- Graph Contrastive Learning。
- Discrete Graph Diffusion。
- Pointer-based Graph Prediction。

F：
- Symmetry-aware Learning。
- Quotient-space Learning。
- Periodic Equivariant Neural Networks。
- Lattice Basis Invariance。

G：
- Cycle Consistency。
- Topology-aware Reconstruction。
- Graph Reconstruction Loss。
- Self-supervised Geometric Learning。

H：
- Learned Optimizers。
- Neural Preconditioners。
- GNN-based Geometry Optimization。
- Unrolled Optimization。

I：
- Retrieval-Augmented Generation for Materials。
- Crystal Graph Matching。
- Structure Retrieval。
- Non-parametric Geometry Initialization。

J：
- Multi-fidelity Active Learning。
- Cost-aware Bayesian Optimization。
- Active Scientific Computing。
- Budgeted Evaluation。

每篇关键论文记录：

- 论文标题。
- 作者。
- 年份。
- 发表会议或期刊。
- DOI/arXiv。
- 原始方法。
- 输入输出表示。
- 网络结构。
- 损失函数。
- 评价数据。
- 计算预算。
- 与当前研究的差异。
- 是否存在直接重复风险。

禁止编造论文。

无法确认的论文元数据必须标记待核实。

最终建立文献对照矩阵。

---

# 十六、P120：数据与文献可行性审计

P120 原则上不启动大规模 GPU 训练。

必须完成：

1. 完整历史源码审计。
2. E1/E3 结果复核。
3. SLI2Cry 基线审计。
4. 同商图多几何统计。
5. 周期对称等价处理。
6. 数据泄漏审计。
7. 十个方向文献查新。
8. 数据和计算资源可行性分析。

最终给十个方向分别打分：

| 评价维度 | 权重 |
|---|---:|
| 计算机算法原创潜力 | 25% |
| 数据和理论可行性 | 20% |
| 可验证的实际收益 | 20% |
| 论文适配度 | 15% |
| 实现成本 | 10% |
| 与第一创新点的衔接 | 10% |

每个方向给出：

- GO。
- CONDITIONAL GO。
- STOP。

禁止所有方向都给 GO。

输出：

P120_Historical_Audit.md

P120_Geometry_Multimodality_Analysis.md

P120_Symmetry_Equivalence_Analysis.md

P120_Dataset_Leakage_Audit.md

P120_Literature_Review.md

P120_Ten_Directions_Comparison.md

P120_Research_Ranking.md

P120_GO_STOP_Decision.md

---

# 十七、P121：十个方向低成本可行性实验

P120 完成后，不立即启动大型训练。

对十个方向分别设计最小可行实验。

要求：

A：
小规模 MDN / CVAE / CFM 比较。

B：
现有 E1/E3 输出上的风险校准和选择性预测。

C：
小规模隐式梯度和有限差分验证。

D：
完整几何质量与部分周期图状态的 Verifier 比较。

E：
周期图表示和等价视图学习的下游验证。

F：
对称规范化与几何对齐损失比较。

G：
几何到周期图的循环一致性 Pilot。

H：
学习型几何优化器与 L-BFGS-B 对照。

I：
周期商图检索和几何迁移 Pilot。

J：
不同评价精度下的成本感知预算分配模拟。

每个方向必须具备：

1. 明确算法定义。
2. 最小可运行实现。
3. 至少一个强基线。
4. 明确的成功指标。
5. 明确的失败判据。
6. 运行成本记录。

所有实验优先复用现有数据和 Checkpoint。

小规模 GPU 预算应先经过 Pilot 估算。

不得直接启动 M 级训练。

如果某方向无法在当前数据下验证，说明缺少什么数据和为什么无法验证。

输出：

P121_A_Conditional_Generation.md

P121_B_Conformal_Risk_Control.md

P121_C_Implicit_Differentiation.md

P121_D_Geometry_Verifier.md

P121_E_Graph_Representation.md

P121_F_Symmetry_Quotient.md

P121_G_Cycle_Consistency.md

P121_H_Learned_Optimizer.md

P121_I_Retrieval_Geometry.md

P121_J_Multifidelity_Search.md

P121_Comparative_Results.md

P121_Final_Ranking.md

P121_GO_STOP_Decision.md

---

# 十八、资源与执行约束

执行顺序：

第一步：只读审计。

第二步：数据和几何等价分析。

第三步：文献查新。

第四步：十个方向算法设计。

第五步：CPU Pilot。

第六步：必要的小规模 GPU Pilot。

第七步：最终方向排序。

资源约束：

- C2/A1 保持冻结。
- 不重新训练 C2。
- 不修改已经完成的历史实验。
- 不删除 D4。
- 不将 D4 强行纳入新几何生成任务。
- 不启动十个方向的大规模训练。
- 不进行大规模 DFT。
- 不抢占其他正式 GPU 任务。
- 不使用未经核实的模型权重。
- 每项 GPU 任务记录 GPU·h。
- 重要结果保留 SHA256。
- 所有 STOP 实验保留。

建议 P120 主要使用 CPU。

P121 根据各方向实际需求使用少量 GPU。

任何单个方向如果预计需要超过 2 GPU·h 的 Pilot，先提交实验计划、预计成本和成功判据，不直接启动。

---

# 十九、最终第二创新点选择标准

P121 完成后，必须从十个方向中选出：

1. 最推荐的主算法方向。
2. 最有价值的辅助机制。
3. 最强的两个对照基线。
4. 明确停止的方向。

最终第二创新点至少需要满足：

- 属于明确的计算机算法问题。
- 有不同于已有方法的实质机制。
- 能够利用现有 SLICES 数据验证。
- 不只是更换网络或损失函数。
- 在公平预算下具有实际收益。
- 有独立测试集。
- 有完整消融。
- 有清楚的失败边界。
- 能与 C2 第一创新点形成合理衔接。

如果 A 的多模态假设不成立，不允许强行选 A。

如果 B 只有统计理论而没有实际加速收益，不允许强行选 B。

如果 H 无法在相同最终物理质量下减少优化成本，不允许选 H。

如果 G 只改善训练损失但没有改善重建结果，不允许选 G。

如果十个方向均未达到标准，允许重新提出第十一个方向，但必须先给出新的计算机问题和可验证假设。

---

# 二十、最终研究目标

第一创新点保持：

**基于动态拓扑状态约束的 SLICES 自回归生成算法。**

第二创新点待定：

从十个计算机研究方向中，通过文献、数据、算法和实验共同确定。

最终论文希望形成：

第一部分：离散周期拓扑生成。

第二部分：连续周期几何生成与可靠重建。

两部分共享 SLICES 周期商图表示，构成完整的离散到连续材料生成方法。

**本阶段的最终交付不是一个预先指定的新模型，而是经过系统比较后选出的、真正具有计算机算法贡献的第二研究方向。**