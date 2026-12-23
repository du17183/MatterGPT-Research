# P122：20-Method Algorithm Discovery Campaign
## SLICES 周期拓扑条件连续几何重建——20 个计算机算法创新点逐项探索

### 一、总体目标

正式启动硕士论文第二创新点探索。

论文第一创新点保持不变：

**A1/C2：基于动态拓扑状态约束的 SLICES 自回归生成算法。**

已经完成相关实验，不允许为了本阶段修改 C2。

第二创新点重新确定为：

**面向 SLICES 周期商图的连续晶体几何重建算法。**

本阶段需要逐个探索 20 个计算机算法候选方向，最终找到一个具有明确算法机制、能够复现收益、适合计算机专业硕士论文的创新点。

要求：

1. 每个方向都要有明确的计算机科学问题。
2. 每个方向都要进行文献查新。
3. 每个方向都要审计现有源码和历史实验。
4. 每个方向都要设计最小可行算法。
5. 每个可行方向都要进行实际 Pilot。
6. 每个方向都要有公平基线。
7. 每个方向都必须有 GO/CONDITIONAL GO/STOP 裁决。
8. 不允许只通过更换网络名称或增加普通 Attention 宣称算法创新。
9. 不允许为了得到正向结果而修改评价标准。
10. 所有失败实验必须保留。

**本阶段的目标不是同时训练 20 个模型，而是按顺序逐个探索，最后从中选出最有价值的第二创新点。**

---

# 二、项目与数据路径

主要项目目录：

@PROJECT_ROOT@/

历史实验目录：

@EARLY_EXPERIMENTS_ROOT@/

重点读取 P120、P121：

@PROJECT_ROOT@/experiments/P120_periodic_geometry_feasibility/

@PROJECT_ROOT@/experiments/P121_periodic_geometry_pilots/

同时检查：

- 原始 SLI2Cry。
- E1/E3。
- P6 解析梯度 L-BFGS-B。
- GFN-FF。
- M3GNet。
- MatterSim。
- 其他历史几何重建代码。

已知数据情况：

- 25,225 条真实几何标签。
- 同周期图、同晶系编码且几何不同的只有 21 组。
- 独立测试中只有 3 组。
- E1/E3 历史权重尚未完整认证。
- P6 是当前重要的解析梯度优化基线。
- P120–P121 的十个方向 CPU 首测全部 STOP。

以上数字必须通过原始数据复核，不能只依赖总结。

特别注意：

之前 Cross-Attention/Gate、Graph Bias、L2 合法集合损失、多视图对比、自监督预训练、FUDGE/MBR 等已经有 STOP 记录。

如果新方向与历史失败实现相同，不允许换名字重新实验。

只有存在明确的新机制，才允许重新放行。

---

# 三、统一研究问题

输入：

SLICES 解码得到的周期商图：

Q=(V,E,T)

其中：

- V：原子节点及元素种类。
- E：周期图边。
- T：整数周期平移标签。

连续几何：

- F：原子分数坐标。
- H：晶胞矩阵。
- G：晶胞度量矩阵。

使用行向量坐标约定：

r=fH

G=HHᵀ

第二创新点研究目标：

如何利用周期商图、初始几何和已有结构信息，高效恢复高质量连续晶体几何。

重点研究：

1. Transformer 如何理解周期拓扑。
2. GNN 如何联合学习拓扑与几何。
3. 如何建立正确的周期几何损失。
4. 如何利用自监督数据。
5. 如何学习几何修正和优化。
6. 如何保证原子置换、原点平移和晶胞等价性。
7. 如何降低几何重建成本。

---

# 四、20 个算法方向及具体执行任务

所有方向统一使用编号 I01–I20。

## 第一组：Transformer 网络架构

### I01：周期拓扑条件残差几何 Transformer

研究问题：

如何让 Transformer 根据 SLICES 周期商图和传统几何初始化，直接预测原子坐标和晶胞的残差？

模型输入：

- 周期商图。
- 初始原子坐标。
- 初始晶胞。
- 周期边标签。

模型输出：

ΔF、ΔH。

最终：

F'=wrap(F0+ΔF)

H'=H0+ΔH

需要实现：

1. 周期商图编码器。
2. 节点特征编码。
3. 周期边特征编码。
4. 初始几何编码。
5. Transformer 主干。
6. 坐标残差预测头。
7. 晶胞残差预测头。

对照：

- 原始 SLI2Cry。
- P6。
- E1/E3 直接回归。
- 普通 GNN 残差。
- Transformer 直接回归。
- Transformer 残差回归。

主要验证：

残差学习是否优于直接预测完整几何。

不得仅凭训练 Loss 下降判定 GO。

### I02：Node-Edge 双类型 Token Transformer

研究问题：

如何让 Transformer 同时学习原子节点和周期边的信息？

设计：

Node Tokens：
- 原子类型。
- 节点身份。
- 初始坐标。

Edge Tokens：
- 起点。
- 终点。
- 整数周期平移。
- 初始边几何。

实现 Node-to-Edge 和 Edge-to-Node 信息交互。

比较：

1. 只有 Node Token。
2. Node + Edge Token。
3. 普通 Graph Bias。
4. 双向交替更新。
5. 不同边 Token 编码。

必须与历史 Graph Bias 失败实验进行差异审查。

### I03：Cycle-Space Token Transformer

研究问题：

周期循环信息能否帮助 Transformer 理解全局晶体几何？

构造：

- Node Tokens。
- Edge Tokens。
- Cycle Tokens。

Cycle Token 包含：
- 周期循环边序列。
- 节点序列。
- 整数周期绕行向量。
- 循环几何特征。

研究：

1. 基本循环基构造。
2. 循环 Token 编码。
3. Cycle-to-Node Attention。
4. Node-to-Cycle Attention。
5. 循环基变化下的表示稳定性。

不能让模型依赖任意生成树或任意选取的循环基。

### I04：拓扑结构驱动的稀疏 Attention Transformer

研究问题：

能否根据周期商图动态确定 Transformer 的 Attention 连接？

比较：

- Dense Attention。
- 一跳邻居 Attention。
- 二跳邻居 Attention。
- 周期循环关联 Attention。
- 局部 + 全局 Attention。

统计：

- 参数量。
- FLOPs。
- 显存。
- 训练时间。
- 推理时间。
- 几何重建质量。

必须证明拓扑稀疏 Attention 不只是减少计算量，还能保留或改善重建能力。

### I05：Local-Global Hierarchical Geometry Transformer

研究问题：

如何联合学习局部化学几何与全局周期结构？

Local 分支：
- 原子配位。
- 键长。
- 键角。
- 局部邻域。

Global 分支：
- 周期循环。
- 晶胞尺度。
- 全局结构关系。

设计层次化跨层信息交互。

比较：

- Local Only。
- Global Only。
- Local + Global。
- 不同融合机制。

不能简单拼接两个已有网络后宣称原创。

### I06：Invariant-Equivariant Dual-Stream Transformer

研究问题：

如何分别处理晶体中的不变信息和等变几何信息？

Scalar Stream：
- 原子种类。
- 周期拓扑。
- 距离。
- 不变特征。

Vector Stream：
- 相对方向。
- 坐标修正。
- 几何向量。

比较：

- 普通 Transformer。
- Scalar-only。
- Vector-only。
- Dual-stream。
- 不同等变交互机制。

必须核查 GeoMFormer、MGT、Crysformer 等已有方法，避免重复普通不变—等变双流结构。

### I07：Recurrent Iterative Refinement Transformer

研究问题：

一次预测完整几何是否不如多次迭代修正？

构造共享参数的 Transformer：

X(t+1)=X(t)+fθ(X(t),Q)

比较：

- 单次预测。
- 2 次迭代。
- 4 次迭代。
- 自适应停止。
- 参数共享与不共享。

重点研究迭代误差、收敛性和端到端计算成本。

### I08：Masked Periodic Geometry Transformer

研究问题：

能否通过自监督预训练学习周期晶体几何规律？

Mask：

- 原子坐标。
- 周期边几何。
- 键长。
- 键角。
- 晶胞参数。

设计：

1. 随机 Mask。
2. 连续坐标恢复。
3. 周期边恢复。
4. 晶胞恢复。
5. 几何关系联合预测。

对照：

- 不预训练。
- 普通随机 Mask。
- 周期结构感知 Mask。
- 多任务 Mask。

必须证明预训练改善独立几何重建。

不得重复历史 REVA 或已经 STOP 的普通无标签预训练方案。

### I09：Multi-Task Geometry Relation Transformer

研究问题：

不同几何任务是否可以共享表示并相互促进？

任务：

- 原子坐标。
- 晶胞度量。
- 周期边长度。
- 键角。
- 配位环境。
- 周期循环闭合。

研究：

- 多任务损失权重。
- 梯度冲突。
- 任务相关性。
- 自适应损失权重。
- 辅助任务消融。

必须验证辅助任务带来的下游几何重建收益。

### I10：Vector-Quantized Geometry Token Transformer

研究问题：

能否将连续几何转换为离散几何 Token，再通过 Transformer 生成？

流程：

连续几何 → VQ-VAE → 几何码本 → Transformer → 解码几何。

比较：

- 普通 VQ-VAE。
- 分层 VQ。
- 局部几何 Token。
- 周期结构条件 Token。

重点评价：

- 量化误差。
- 码本利用率。
- 重建精度。
- 周期合法性。
- 下游优化成功率。

真实多模态数据不足时，不允许将 VQ 码本多样性解释为真实几何多模态。

---

## 第二组：训练目标与表示学习

### I11：不确定性感知几何残差预测

网络同时预测：

- 几何修正均值。
- 几何修正方差或协方差。

研究异方差回归、多维不确定性建模和不确定性校准。

必须验证预测不确定性是否与真实几何误差相关。

### I12：拓扑—几何双向循环一致性

构建：

Q → Geometry → Q'

比较：

- 普通几何监督。
- 几何监督 + 图重建损失。
- 双向周期边一致性。
- 软化几何到图的匹配损失。

必须避免仅仅恢复拓扑却产生原子碰撞等无效几何。

### I13：对称商空间几何损失

研究以下等价关系：

- 原点平移。
- 原子置换。
- 周期图自同构。
- 晶胞基变换。

比较：

- 原始 MSE。
- 原子置换对齐。
- 原点平移对齐。
- 完整周期等价对齐。

重点是将等价性纳入训练目标，而不是仅在评估时做后处理。

### I14：周期循环闭合辅助预测

对每个基本周期循环预测几何闭合误差。

设计循环辅助损失：

L_cycle。

比较：

- 无循环损失。
- 普通闭合损失。
- 周期标签感知闭合损失。
- 多循环联合监督。

检查循环基不变性。

### I15：Force/Energy-conditioned Geometry Refinement

将独立势函数预测的力、能量和应力作为条件输入。

模型预测：

ΔX=fθ(Q,X,F,E)

比较：

- 纯几何监督。
- 几何 + 力监督。
- 几何 + 能量监督。
- 联合条件修正。

严格区分训练势函数和独立评价势函数，避免评价泄漏。

---

## 第三组：局部优化和学习型算法

### I16：Local Subgraph Anomaly Detection and Repair

研究：

- 局部异常原子识别。
- 周期边异常识别。
- 局部配位异常识别。
- 局部几何修复。

先统计历史失败案例的误差是否局部集中。

如果误差主要是全局性的，停止该方向。

### I17：Conformal Geometry Verifier

建立几何质量预测器和风险校准机制。

比较：

- 固定阈值。
- Logistic Regression。
- MLP。
- Split Conformal。
- Learn-then-Test。

目标是在预设风险约束下提高快速重建接受率。

必须与 P120 的风险控制负结果对照，证明新方案能够真正降低端到端成本。

### I18：Energy-Monotone Learned Optimizer

学习几何优化更新：

X(t+1)=X(t)+ΔXθ

加入：

- 信赖域。
- 能量下降检查。
- 最大原子位移限制。
- 不安全更新回退。
- L-BFGS-B 安全后备。

与 P121 的学习型预条件器严格区分。

必须比较最终物理质量和实际墙钟时间。

### I19：Differentiable Unrolled Geometry Optimization

将几何优化过程展开为可微模块：

X0 → X1 → ... → XT

比较：

- 固定优化器。
- Unrolled L-BFGS。
- Implicit Differentiation。
- 联合几何预测和优化。

重点验证梯度正确性、训练稳定性和最终几何收益。

### I20：Periodic Rigidity-aware Reduced-space Optimization

利用周期刚性矩阵和周期图结构，识别：

- 冗余自由度。
- Gauge 自由度。
- 柔性模式。
- 约束冗余。

研究精确变量约简和 Reduced-space Optimization。

必须证明原始目标函数和可行域保持不变。

不能将普通 Gauge Fixing 或标准 Schur Complement 直接包装成原创算法。

---

# 五、统一基线和数据协议

所有方向尽可能共享统一基线。

B0：原始 SLI2Cry。

B1：P6 解析梯度 L-BFGS-B。

B2：E1/E3 确定性几何回归。

B3：普通 GNN 几何回归。

B4：普通 Transformer 几何回归。

B5：普通 GNN 残差网络。

注意：

E1/E3 历史权重尚未完整认证。

必须先恢复可复现训练配置，或者重新训练可信基线。

不能使用未经认证的权重作为正式对照。

## 数据划分

必须按规范化结构等价类划分。

防止：

- 同一晶体不同原子排列进入不同数据集。
- 同一晶体不同原点表示进入不同数据集。
- 同一周期商图的等价序列化形式泄漏。
- 同一结构的不同 CIF 文件发生泄漏。

建立：

- Structure-held-out Test。
- Quotient-graph-held-out Test。
- View-held-out Test。

分别报告。

## 评价指标

几何准确性：

- Periodic Fractional Coordinate Error。
- Cell Metric Error。
- StructureMatcher RMSD。
- Geometry Reconstruction Success。

结构合法性：

- CIF 解析成功率。
- 周期边标签一致性。
- 原子最小距离。
- 几何合法率。
- 弛豫收敛率。

物理质量：

- 最终能量。
- Maximum Atomic Force。
- 独立势函数弛豫结果。
- 必要的 DFT 交叉验证。

计算效率：

- 训练 GPU·h。
- 推理 GPU·h。
- CPU 时间。
- 端到端墙钟时间。
- 每个成功重建结构的成本。

所有结果都必须使用相同评价标准。

---

# 六、统一探索流程

20 个方向严格按顺序执行。

不允许 20 个方向同时启动训练。

每个方向采用以下流程：

### Stage 1：历史代码和文献审计

检查：
- 是否已经做过。
- 是否有相似失败实验。
- 是否已有完全相同的公开方法。
- 是否有可用开源代码。
- 是否适合当前数据。

如果与历史 STOP 实验没有实质区别，直接 STOP。

### Stage 2：最小算法实现

只实现核心机制。

不加入额外模块。

保留原始基线。

### Stage 3：CPU 验证

检查：
- 输入输出。
- 周期性。
- 对称性。
- 梯度。
- 数值稳定性。
- 代码测试。

CPU 测试未通过，不允许使用 GPU。

### Stage 4：小规模 Pilot

对通过前面阶段的方法开展小规模训练或推理实验。

每个方向的 GPU Pilot 原则上不超过 2 GPU·h。

如果预计超过 2 GPU·h，必须先提交资源预算和实验计划。

### Stage 5：GO/STOP

GO：
算法机制明确，Pilot 相对公平基线有可复现收益。

CONDITIONAL GO：
存在积极信号，但还缺少关键证据。

STOP：
没有实际收益、与已有方法重复或不适合当前数据。

每个方向完成后必须先保存报告、代码、配置和 SHA256，再进入下一个方向。

---

# 七、执行顺序

按照以下顺序探索：

第一批：Transformer 主线。

1. I01 残差几何 Transformer。
2. I02 Node-Edge Token Transformer。
3. I03 Cycle-Space Token Transformer。
4. I04 拓扑稀疏 Attention。
5. I05 Local-Global Transformer。
6. I06 Invariant-Equivariant Transformer。
7. I07 Recurrent Refinement Transformer。
8. I08 Masked Geometry Transformer。
9. I09 Multi-Task Geometry Transformer。
10. I10 VQ Geometry Token Transformer。

第二批：表示学习和训练目标。

11. I11 不确定性感知几何预测。
12. I12 拓扑—几何循环一致性。
13. I13 对称商空间几何损失。
14. I14 周期循环辅助预测。
15. I15 Force/Energy-conditioned Refinement。

第三批：优化与学习型算法。

16. I16 局部子图修复。
17. I17 Conformal Geometry Verifier。
18. I18 Energy-Monotone Learned Optimizer。
19. I19 Differentiable Unrolled Optimization。
20. I20 Periodic Rigidity-aware Optimization。

如果前一个方向的实现可以作为后一个方向的基线，可以复用，但必须保持独立配置和结果。

特别注意：

I01 是所有 Transformer 方向的基础基线。

I02-I07 主要研究架构机制。

I08-I15 主要研究训练目标和表示学习。

I16-I20 主要研究优化与推理机制。

不能将多个方向叠加后，无法判断究竟是哪一个机制产生收益。

---

# 八、每个方向的正式实验放行标准

正式三 Seed 训练必须满足：

1. CPU 单元测试通过。
2. 数据划分无泄漏。
3. 至少一个公平基线完整运行。
4. 几何误差有明确改善。
5. 结构合法率没有明显下降。
6. 优化后物理质量没有明显下降。
7. 训练和推理成本可接受。
8. 算法机制区别于现有方法。

如果只改善训练 Loss，不改善独立测试结果，STOP。

如果只改善代理模型评分，不改善独立几何评价，CONDITIONAL GO 或 STOP。

如果只减少迭代次数，没有降低总墙钟时间，不能宣称算法加速。

如果仅增加参数量获得收益，必须与参数量匹配基线对照。

---

# 九、最终成果归档

建立总目录：

@PROJECT_ROOT@/experiments/P122_20_algorithm_discovery/

每个方向建立独立目录：

I01_residual_geometry_transformer/

I02_node_edge_token_transformer/

I03_cycle_space_token_transformer/

I04_topology_sparse_attention/

I05_local_global_transformer/

I06_invariant_equivariant_transformer/

I07_recurrent_refinement_transformer/

I08_masked_geometry_transformer/

I09_multitask_geometry_transformer/

I10_vq_geometry_token_transformer/

I11_uncertainty_geometry/

I12_topology_geometry_cycle/

I13_symmetry_quotient_loss/

I14_cycle_closure_prediction/

I15_force_energy_conditioned_refinement/

I16_local_subgraph_repair/

I17_conformal_geometry_verifier/

I18_energy_monotone_optimizer/

I19_differentiable_unrolled_optimization/

I20_periodic_rigidity_optimization/

每个方向交付：

1. Literature_Review.md
2. Historical_Audit.md
3. Algorithm_Design.md
4. Implementation.md
5. Experiment_Protocol.md
6. Pilot_Results.md
7. Ablation_Results.md
8. Compute_Cost.md
9. GO_STOP_Decision.md
10. SHA256SUMS

总目录交付：

P122_20_Directions_Registry.csv

P122_Literature_Comparison.md

P122_Algorithm_Ranking.md

P122_Overall_Decision.md

P122_SHA256SUMS

---

# 十、最终第二创新点筛选

所有 20 个方向探索完成后，按以下维度打分：

| 评价维度 | 权重 |
|---|---:|
| 计算机算法原创潜力 | 25% |
| 独立测试集实际收益 | 25% |
| 与现有研究差异 | 15% |
| 数据可行性 | 10% |
| 计算成本 | 10% |
| 消融和理论可解释性 | 10% |
| 与 C2 的衔接 | 5% |

最终必须选择：

- 最推荐的第二创新点。
- 最有价值的辅助机制。
- 最强的三个基线。
- 应当停止的全部方向。

不允许所有方向都获得 GO。

不允许仅凭文献中没有发现相同标题就宣称原创。

不允许将普通 Transformer、GNN、Attention、MTP、MaxMin 直接包装成原创算法。

如果 20 个方向都不满足标准，允许提出新的方向，但必须说明为什么之前 20 个方向均未通过。

---

# 十一、执行约束

1. C2/A1 保持冻结。
2. 不修改已经完成的 P115-P121。
3. 不覆盖历史 Checkpoint。
4. 不删除失败实验。
5. 不启动 20 个方向的并行大规模训练。
6. 不为了获得正向结果修改测试集。
7. 不将同一结构的不同表示分到不同数据集。
8. 不将代理质量称为真实 DFT 物理质量。
9. 不允许没有独立测试结果就宣布 GO。
10. 每项 GPU 任务记录实际 GPU·h。

建议顺序：

先完成 I01。

I01 的基线、数据和训练流程可靠后，再继续 I02。

依次推进，允许对重复或明显不可行的方向提前 STOP，但必须保留停止理由。

**不要求每个方向都训练到三 Seed。只有通过 Pilot 的方向才进入正式实验。**

---

# 十二、最终研究目标

论文第一创新点：

**基于动态拓扑状态约束的 SLICES 自回归生成算法。**

论文第二创新点：

从 20 个算法候选中通过实际实验确定。

目标是形成：

离散周期拓扑生成 → 连续晶体几何重建。

两个创新点都必须体现计算机算法设计，而不是单纯的材料参数优化。

**现在正式开始 P122，首先执行 I01：周期拓扑条件残差几何 Transformer。完成 I01 的文献审计、代码实现、CPU 测试和最小 Pilot 后，再决定是否继续 I02。不要等待 20 个方向全部调研结束才开始第一个实验。**