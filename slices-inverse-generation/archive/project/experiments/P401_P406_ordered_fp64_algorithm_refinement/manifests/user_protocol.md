# P401–P406：求解语义保持的保序 FP64 批量有限差分算法深化与最终验证

## 一、项目目标

项目根目录：

@PROJECT_ROOT@/

研究系统：

MatterGPT + SLICES + C2 + P96 + D4。

第二创新点：

**求解语义保持的保序 FP64 批量有限差分与物理评价预算控制方法。**

英文工作名称：

Solver-Semantics-Preserving Ordered Batched FP64 Finite Differences with Physical Evaluation Budget Control。

本轮不是重新寻找创新点，而是完善已经通过独立实验验证的 B。

研究目标：

1. 明确 B 的真实算法机制。
2. 研究浮点执行顺序对数值差分和优化轨迹的影响。
3. 完善批量差分的确定性执行机制。
4. 完善真实物理评价预算控制。
5. 研究不同批量规模和内存约束下的执行效率。
6. 与普通 NumPy 向量化、无序批量差分建立更完整的公平对照。
7. 形成可以直接写入硕士论文的方法定义、伪代码、正确性分析和实验结果。

最终要求：

**不仅证明 B 比 D01 快，还要解释 B 为什么能够在批量执行时保持原始求解语义，以及新增机制相对普通批量有限差分究竟解决了什么问题。**

---

# 二、论文研究框架冻结

### 2.1 第一创新点

C2：基于动态周期拓扑状态的自回归约束解码算法。

永久冻结。

不得修改原始 C2。

### 2.2 第二创新点

B：求解语义保持的保序 FP64 批量有限差分与物理评价预算控制方法。

作为本轮唯一重点研究方向。

不得将 C、D4、MTP、M01 或 S01 强行组合进 B。

### 2.3 系统模块

D4：质量过滤与 MaxMin 候选选择。

保持原有定位。

### 2.4 工程优化

D01：保序根路径共享。

保留为 P96 重建后端的工程优化。

### 2.5 其他历史成果

C：反例驱动恢复，保留为未来工作。

K2/MTP：保留为历史训练研究。

S01：当前版本 STOP。

本轮不重新开展这些方向。

---

# 三、必须继承的 P396–P400 证据

读取：

@PROJECT_ROOT@/experiments/P396_P400_final_second_contribution_validation/

重点文件：

- P400_README.md
- P400_Thesis_Contribution_Definition.md
- P400_Objective_Counter_Analysis.md
- P400_Maxfun_Semantics.md
- P400_Maxfun_Counterexample_Analysis.md
- P400_B_Strong_Baseline_Results.csv
- P400_B_Ablation_Results.csv
- P400_B_Independent_Results.csv
- P400_Paired_Effects.csv
- P400_Thesis_Recommendation.md
- B 的真实实现源码
- D01 的真实实现源码

实际文件路径必须核验。

## 3.1 P400 独立实验结果

30 个未用于 B 调参的持出组成。

| 公平对照 | 完整 P96 降时 | 配对 95% CI |
|---|---:|---|
| 相同求解与停止语义 | 12.01% | [5.83%, 17.56%] |
| 相同严格物理评价上限 | 10.27% | [5.42%, 14.07%] |
| 关闭逐点诊断后的轻观测复核 | 14.04% | [4.05%, 21.98%] |

其他证据：

- B 求解轨迹一致率：30/30。
- B 与 D01 共同写出的 CIF：29/29 字节一致。
- 扰动行倒序并按原索引回填后保持一致。
- 关键机制位于单个目标内部的浮点运算和归约顺序。

普通 NumPy 向量化：

- 完整耗时与 B 接近。
- 求解轨迹一致率只有 15/30。

因此，本轮必须重点研究：

为什么 B 能保持求解轨迹，而普通 NumPy 向量化不能？

不能仅用性能差异解释这一现象。

## 3.2 maxfun 反例已经处理

旧反例：

D01 触及函数评价上限。

B 继续迭代并最终收敛。

最终 CIF 和力摘要不同。

经过物理评价计数器修正：

相同求解语义下：

- 两臂均执行 15,022 次物理评价。
- 停止于同一终态。

相同严格物理评价上限 15,000 次：

- 两臂均在 14,985 次停止。

必须保留这两种协议。

不能将它们混为一个实验。

## 3.3 研究边界

当前证据来自冻结 CPU P96 数值环境。

不能声称已经验证：

- GPU 加速。
- 跨 CPU 架构泛化。
- 所有 SciPy 版本。
- 所有优化器。
- 所有有限差分目标函数。

本轮研究范围仍然是当前 P96 Stage 2。

---

# 四、P401：B 的源码与数学机制审计

这是本轮的第一项工作。

不能直接开始调 Batch Size。

先恢复真实算法。

## 4.1 原始有限差分定义

读取 P96 Stage 2 实际使用的差分实现。

明确：

- 优化变量维度。
- 变量排列。
- 差分公式。
- 差分步长。
- 单边或中心差分。
- 边界处理。
- FP64 使用位置。
- Objective 数学定义。
- Objective 内部计算顺序。
- 归约方式。
- 梯度分量恢复顺序。

不能假设所有变量都使用同一种差分公式。

必须以实际源码为准。

设：

\[
x=(x_1,x_2,\ldots,x_n)
\]

对于第 i 个变量，使用原始 P96 实际差分公式：

\[
g_i(x)=FD_i(f,x,h_i)
\]

这里 FD_i 必须按照真实实现展开。

不能为了方便改变差分方法或 h_i。

## 4.2 B 的真实执行流程

从源码恢复：

1. 原始变量读取。
2. 扰动任务构建。
3. 扰动向量生成。
4. 批量分组。
5. FP64 数据准备。
6. Objective 计算。
7. Objective 内部浮点运算。
8. Reduction。
9. 批量结果读取。
10. 原始扰动索引映射。
11. 梯度恢复。
12. 返回优化器。

重点区分：

A. 扰动行的执行顺序。

B. 扰动行对应的梯度分量顺序。

C. 单个 Objective 内部的浮点计算顺序。

D. 单个 Objective 内部的 Reduction 顺序。

P400 已经指出，关键机制位于单个 Objective 内部的浮点运算和归约顺序。

因此不能把算法贡献简单描述为：

将扰动行排序后批量计算。

必须准确指出实际保持了什么数值顺序。

## 4.3 普通 NumPy 向量化的数值差异

专门分析普通 NumPy 向量化为什么只有 15/30 条轨迹一致。

比较：

- 标量 Objective。
- NumPy 批量 Objective。
- B 批量 Objective。

检查：

- 中间变量 Dtype。
- 数组内存布局。
- Reduction Axis。
- Reduction Tree。
- SIMD 执行。
- BLAS 调用。
- 多线程归约。
- 中间数组生成。
- 浮点加法顺序。
- 浮点乘法顺序。
- 结果写回顺序。

对每个 Objective 建立数值差异分析。

不能只报告最终梯度不一致。

必须找到导致数值差异的具体计算步骤。

## 4.4 建立算法形式化定义

根据源码建立三个机制。

机制 A：保序批量目标评价。

机制 B：确定性梯度重构。

机制 C：物理评价预算控制。

如果源码证明这三项中某项并不存在，就不能在论文中虚构。

必须把算法定义与真实实现一一对应。

## 4.5 P401 输出

- P401_B_Source_Audit.md
- P401_Finite_Difference_Mathematics.md
- P401_B_Algorithm_Flow.md
- P401_Objective_Operation_Order.csv
- P401_Reduction_Order_Analysis.md
- P401_NumPy_Divergence_Analysis.md
- P401_B_Mechanism_Definition.md
- P401_GO_STOP_Decision.md

---

# 五、P402：批量规模、扰动顺序和数值一致性深化

本阶段研究 B 的执行稳定性。

不能修改原始差分数学定义。

## 5.1 实验目标

验证：

改变批量大小、扰动任务排列和分块方式后，B 是否能够保持原始数值差分结果和求解轨迹。

## 5.2 Batch Size 对照

使用：

- Batch=1。
- Batch=2。
- Batch=4。
- Batch=8。
- Batch=16。
- 更大批量仅在内存允许时测试。

实际 Batch Size 以变量维度和目标函数输入 Shape 为准。

不能强行使用不适合的 Batch Size。

## 5.3 扰动顺序对照

比较：

A. 原始扰动顺序。

B. 扰动行倒序。

C. 固定随机排列。

D. 按原索引回填。

E. 分块扰动。

F. 分块后按原索引恢复。

重点：

扰动行顺序是否影响结果？

结果回填是否严格保持梯度分量对应关系？

批量分块是否改变单个 Objective 的内部浮点执行顺序？

## 5.4 内部归约顺序对照

这是本阶段最重要的机制实验。

建立：

R0：原始标量 Reduction。

R1：普通 NumPy Reduction。

R2：改变归约顺序。

R3：B 保持原始 Reduction 顺序。

R4：不同批量布局下保持原始 Reduction。

必须明确：

哪些归约顺序改变会导致梯度数值变化？

哪些变化虽然存在浮点差异，但不足以改变求解轨迹？

哪些变化会触发 L-BFGS-B 的线搜索决策变化？

不能把所有浮点差异都认定为有实际影响。

## 5.5 数值正确性层次

建立四级一致性。

### Level 1：Objective 一致性

逐个扰动点比较：

- 输出 FP64 数值。
- 绝对误差。
- 相对误差。
- Bitwise Equality。

### Level 2：Gradient 一致性

比较：

- 每个梯度分量。
- 梯度范数。
- 最大分量误差。
- Gradient Cosine。

### Level 3：优化器轨迹一致性

比较：

- 迭代次数。
- 每次 x。
- 每次 f。
- 每次 g。
- Line Search 试探点。
- Accept/Reject。
- L-BFGS-B 状态。
- 停止原因。

### Level 4：最终重建一致性

比较：

- 最终变量。
- 晶胞。
- 原子坐标。
- 最大力。
- 结构匹配。
- CIF 字节。

必须区分数值误差和结构差异。

同一平台和冻结软件环境下，优先要求严格一致。

跨平台测试时，必须采用明确的数值容差和结构等价协议。

## 5.6 多线程稳定性

主实验固定 CPU 线程数。

补充测试：

- 单线程。
- 双线程。
- 四线程。
- 实际可用线程配置。

如果多线程 Reduction 改变数值顺序，必须记录。

不能将不同线程配置的结果直接混在主要公平比较中。

## 5.7 P402 输出

- P402_Batch_Size_Comparison.csv
- P402_Perturbation_Order_Results.csv
- P402_Chunking_Results.csv
- P402_Reduction_Order_Results.csv
- P402_Objective_Accuracy.csv
- P402_Gradient_Accuracy.csv
- P402_Solver_Trajectory_Results.csv
- P402_Final_Geometry_Results.csv
- P402_CPU_Thread_Results.csv
- P402_GO_STOP_Decision.md

---

# 六、P403：物理评价预算控制机制完善

本阶段研究真实计算预算的统一管理。

## 6.1 计数体系

必须保留以下独立计数器：

logical_fun_requests。

physical_scalar_evaluations。

batch_invocations。

gradient_requests。

perturbation_evaluations。

line_search_evaluations。

cache_hits。

failed_evaluations。

retry_evaluations。

optimizer_nfev。

optimizer_njev。

所有计数器必须能够通过原始日志复算。

不能将外层批量调用次数当作实际 Objective 评价次数。

## 6.2 预算单位

定义物理评价预算：

\[
B_{\mathrm{physical}}
\]

每执行一次真实标量 Objective，消耗一个物理评价预算。

对于批量 Objective：

一次外层调用包含 N 个实际扰动点，则最多消耗 N 个物理评价预算。

缓存命中：

- 计入逻辑请求。
- 不计入真实物理计算。

失败的真实计算：

只要已经实际开始执行，就必须按预先定义的规则计入成本。

重试：

每次真实重新计算都计入物理预算。

## 6.3 原子批量预算预留

研究批量任务的预算预留机制。

假设一个梯度需要 N 个物理 Objective 评价。

剩余预算：

R。

当 R<N 时，不允许直接启动一个完整批量梯度后再超出预算。

采用：

1. 批量任务预估。
2. 预算原子预留。
3. 批量执行。
4. 成功后提交预算。
5. 失败后按实际已执行评价数记账。
6. 未执行部分释放预留。
7. 不完整梯度不得返回优化器。
8. 记录预算耗尽原因。

不能将部分梯度误认为完整梯度。

## 6.4 两种停止协议

### 协议 A：原生求解语义

保留：

- SciPy 原生迭代逻辑。
- 原始 maxfun。
- 原始 maxiter。
- 原始 ftol。
- 原始 gtol。
- 原始线搜索。
- 原始终止检查。

记录真实物理评价次数，但不改变原生停止条件。

### 协议 B：严格物理评价预算

使用统一外部预算控制器。

所有对照方法：

- 使用相同物理评价上限。
- 使用相同预算预留策略。
- 使用相同完整梯度要求。
- 使用相同预算耗尽规则。

不能只给 B 增加预算控制器，而让基线不受控制。

## 6.5 异常情况测试

至少测试：

1. 剩余预算不足一个完整梯度。
2. 剩余预算刚好足够一个完整梯度。
3. Batch 中部分 Objective 执行失败。
4. 某个扰动点发生数值异常。
5. 缓存命中。
6. 线搜索重复请求。
7. 达到 maxfun。
8. 达到 maxiter。
9. 正常收敛。
10. 异常终止。
11. 中断恢复。
12. 预算预留后进程异常退出。

如果测试中发现新的问题，先修复并回归。

## 6.6 预算控制正确性

必须满足：

\[
N_{\mathrm{physical}}\leq B_{\mathrm{physical}}
\]

同时保证：

- 不漏记真实评价。
- 不重复记账。
- 不允许超预算。
- 不返回不完整梯度。
- 预算耗尽状态可追踪。
- 所有方法使用一致协议。

## 6.7 P403 输出

- P403_Physical_Evaluation_Counter.md
- P403_Budget_Reservation_Algorithm.md
- P403_Budget_Controller.py
- P403_Native_Stop_Semantics.csv
- P403_Strict_Budget_Results.csv
- P403_Budget_Boundary_Tests.csv
- P403_Failure_Accounting.csv
- P403_Recovery_Accounting.csv
- P403_GO_STOP_Decision.md

---

# 七、P404：自适应批量规模与内存效率深化

本阶段是 B 的性能完善。

必须先通过 P402 和 P403。

## 7.1 研究目标

在保持 B 的数值语义和物理评价预算正确性的条件下，研究如何选择批量大小和分块方式。

## 7.2 固定 Batch 基线

比较：

- Batch=1。
- Batch=2。
- Batch=4。
- Batch=8。
- Batch=16。

记录：

- 单梯度时间。
- Stage 2 总时间。
- 完整 P96 时间。
- 峰值工作数组。
- 进程峰值 RSS。
- 目标评价次数。
- 梯度一致性。

## 7.3 自适应 Batch Size

研究：

\[
K^*=f(n,M_{\mathrm{available}},B_{\mathrm{remaining}})
\]

其中：

- n：优化变量数量。
- M_available：可用内存。
- B_remaining：剩余物理评价预算。
- K*：批量大小。

可以研究：

- 固定批量。
- 内存上限批量。
- 预算上限批量。
- 内存与预算联合控制。

但是自适应批量不能改变梯度数学定义。

不能因为最后一批较小就遗漏某些扰动点。

## 7.4 内存测量

历史结果：

工作数组估算：

7.37 MB → 0.523 MB。

但进程峰值 RSS 没有相应下降。

因此本轮必须区分：

- 理论工作数组。
- 实际临时数组。
- NumPy 内存分配。
- 进程 RSS。
- 峰值 RSS。
- 内存分配次数。

不能把工作数组估算减少描述成进程内存下降。

## 7.5 自适应方案的正确性

对每个 Batch 配置验证：

- Objective 一致性。
- Gradient 一致性。
- Solver Trajectory。
- 停止原因。
- 终态。
- CIF。

如果自适应批量改变了数值执行顺序，必须检查是否改变原始求解轨迹。

如果无法保持一致，标记为近似模式，不得与严格保序模式混为一谈。

## 7.6 P404 输出

- P404_Batch_Size_Profile.csv
- P404_Adaptive_Batch_Algorithm.md
- P404_Memory_Profile.csv
- P404_Workspace_Analysis.csv
- P404_Process_RSS.csv
- P404_Runtime_Comparison.csv
- P404_Trajectory_Consistency.csv
- P404_GO_STOP_Decision.md

---

# 八、P405：最终强基线与独立确认

这是本轮最后的性能验证。

## 8.1 实验臂

B0：D01 + 原始串行 FP64 差分。

B1：D01 + 普通 NumPy 向量化差分。

B2：D01 + 无序批量 FP64 差分。

B3：D01 + 原始保序 FP64 批量差分。

B4：D01 + 完善后的保序 FP64 批量差分。

B5：D01 + 完善后的保序 FP64 + 自适应批量规模（仅当 P404 通过）。

所有实验臂使用相同：

- P96 版本。
- Objective。
- 差分公式。
- 差分步长。
- FP64 精度。
- L-BFGS-B。
- 收敛阈值。
- 停止协议。
- CPU 环境。

## 8.2 数据划分

必须区分：

历史 P370 的 64 个结构。

P400 的 30 个持出组成。

P401–P404 的新开发数据。

P405 的新独立测试数据。

历史 P370 和 P400 结果作为冻结历史证据。

不得再次使用它们调整 Batch Size、内存阈值或执行参数。

新开发集用于调参。

新独立测试集用于最终确认。

建议：

- 新开发集：至少 20 个独立结构。
- 新独立测试集：至少 30 个独立结构，条件允许时达到 64 个。

如果自然可用数据不足，使用全部可用结构，并明确统计功效限制。

## 8.3 正确性评价

必须记录：

- Objective Bitwise Equality。
- Gradient Bitwise Equality。
- Solver Trajectory Equality。
- Optimizer Termination Equality。
- Physical Evaluation Count。
- CIF Byte Equality。
- Structural Equivalence。
- Geometry Error。
- Maximum Force Difference。

不能将 CIF 字节不一致直接认定为结构不一致。

## 8.4 性能评价

局部：

- 单梯度时间。
- 每批次时间。
- Objective 评价时间。
- 目标评价次数。
- 工作数组峰值。
- RSS。

完整 P96：

- Stage 2 时间。
- 总重建时间。
- P50。
- P95。
- 成功率。
- 每个成功 CIF 的成本。

## 8.5 统计分析

采用结构级配对 Bootstrap。

报告：

- 平均降时。
- 中位降时。
- 95% CI。
- 不同结构复杂度下的收益。
- 快结构和慢结构的差异。

不能把同一个结构的多个梯度点当成独立统计样本。

不能只报告最慢结构的加速。

## 8.6 放行条件

最终完善版本必须：

1. 保持原始差分数学定义。
2. 通过数值正确性。
3. 通过真实物理评价预算审计。
4. 不改变预定求解停止语义。
5. 相对最强公平基线有实际收益。
6. 不降低重建正确性。
7. 不产生不可接受的内存开销。

如果完善版本没有超过 P400 原始 B：

保留原始 B，不强行加入无收益扩展。

如果新版本在部分结构上更快、部分结构上更慢：

明确报告适用范围。

不能为了获得更好的总体平均值而删除困难结构。

## 8.7 P405 输出

- P405_Test_Manifest.csv
- P405_Strong_Baseline_Results.csv
- P405_Objective_Consistency.csv
- P405_Gradient_Consistency.csv
- P405_Solver_Trajectory_Results.csv
- P405_Budget_Results.csv
- P405_Runtime_Results.csv
- P405_Memory_Results.csv
- P405_Geometry_Results.csv
- P405_Paired_Effects.csv
- P405_GO_STOP_Decision.md

---

# 九、P406：算法最终定义与硕士论文交付

本阶段不再增加新算法方向。

重点是把 B 固化为完整方法。

## 9.1 最终算法名称

建议：

**求解语义保持的保序 FP64 批量有限差分与物理评价预算控制方法。**

英文：

Solver-Semantics-Preserving Ordered Batched FP64 Finite Differences with Physical Evaluation Budget Control。

如果源码审计发现名称与真实机制不完全一致，应根据实际算法修改名称。

不能为了保留名称而改变事实。

## 9.2 最终算法组成

必须根据实验结果确定以下机制：

A. 保序批量目标评价。

B. 确定性梯度重构。

C. 物理评价预算控制。

D. 自适应批量规模（只有通过实验才纳入）。

E. 内存受限分块执行（只有实际收益通过才纳入）。

未通过的扩展只能放在讨论或未来工作中。

## 9.3 伪代码

输出完整算法伪代码。

建议包含：

输入：

- 优化变量 x。
- Objective f。
- 差分步长 h。
- 批量大小 K。
- 物理评价预算 B。
- 原始变量顺序。

执行：

1. 构建有限差分扰动任务。
2. 按保序规则组织扰动。
3. 预留物理评价预算。
4. 执行 FP64 批量 Objective。
5. 保持 Objective 内部关键运算与归约顺序。
6. 记录实际物理评价次数。
7. 按原始扰动索引恢复结果。
8. 计算梯度。
9. 检查完整梯度。
10. 返回优化器。

必须以真实源码为准。

不能将伪代码中没有实现的机制写成实际算法。

## 9.4 正确性分析

研究并明确说明：

1. 扰动任务与变量之间的映射正确性。
2. 批量执行不改变单个 Objective 的数学定义。
3. 内部 FP64 运算与归约顺序的保持条件。
4. 梯度结果恢复的正确性。
5. 物理评价预算不会超限。
6. 不完整梯度不会被提交给优化器。
7. 原始停止语义的保持范围。

严格区分：

数学等价。

浮点数值一致。

Bitwise Equality。

求解轨迹一致。

最终结构等价。

不能将这些概念混为一谈。

## 9.5 复杂度分析

定义：

- n：优化变量数量。
- m：单个 Objective 的计算成本。
- K：批量规模。
- B：物理评价预算。
- M：批量工作内存。

比较：

原始串行差分：

O(nm)。

批量差分：

必须根据实际实现分析。

不能仅凭并行执行就写成 O(nm/K)。

因为批量计算仍然可能执行 n 次实际 Objective。

重点分析：

- 理论计算量。
- 执行调度成本。
- 批量数据准备。
- 内存成本。
- 目标函数评价次数。
- 实际墙钟时间。

## 9.6 论文实验章节

建议包括：

1. 原始有限差分计算瓶颈。
2. 普通向量化差分的数值问题。
3. 保序批量执行机制。
4. FP64 数值一致性。
5. 确定性梯度重构。
6. 物理评价预算控制。
7. Batch Size 消融。
8. Reduction Order 消融。
9. 与普通 NumPy 向量化对照。
10. 完整 P96 独立实验。
11. 适用范围和局限。

## 9.7 与相关工作的差异

查阅：

- Finite Difference Methods。
- Vectorized Finite Differences。
- Batched Numerical Differentiation。
- Deterministic Floating-Point Computation。
- Reproducible Reduction。
- Numerical Optimization。
- SciPy L-BFGS-B。
- Scientific Computing Execution Optimization。

允许已有相关工作。

重点说明：

已有方法解决什么问题？

B 增加了什么机制？

为什么普通向量化没有达到相同的求解轨迹一致性？

物理评价预算控制解决了什么问题？

在 P96 中获得了什么额外收益？

不能宣称发明了有限差分、FP64 或批量计算。

## 9.8 P406 最终输出

- P406_README.md
- P406_Final_Algorithm_Definition.md
- P406_Algorithm_Pseudocode.md
- P406_Mathematical_Definition.md
- P406_Correctness_Analysis.md
- P406_Complexity_Analysis.md
- P406_Batch_Size_Results.csv
- P406_Reduction_Order_Results.csv
- P406_Budget_Control_Results.csv
- P406_Memory_Results.csv
- P406_Strong_Baseline_Results.csv
- P406_Independent_Confirmation.csv
- P406_Paired_Effects.csv
- P406_Literature_Comparison.md
- P406_Claim_Evidence_Matrix.md
- P406_Thesis_Chapter_4.md
- P406_Thesis_Contribution_Definition.md
- P406_Thesis_Recommendation.md
- P406_GO_STOP_Decision.md
- SHA256SUMS

---

# 十、资源预算

本轮以 CPU 实验为主。

建议 GPU 预算：

0 GPU·h。

除非真实实现中存在必须使用 GPU 的计算，否则不得强行迁移。

建议 CPU 预算：

根据现有 P96 单次重建时间和可用计算资源制定。

正式运行前检查：

- CPU 核数。
- 内存。
- NUMA。
- BLAS/OpenMP。
- Python。
- NumPy。
- SciPy。
- P96 版本。

固定主要实验环境。

不得抢占共享任务。

不得杀死其他进程。

如果环境发生变化，必须记录。

---

# 十一、实验目录

根目录：

@PROJECT_ROOT@/experiments/P401_P406_ordered_fp64_algorithm_refinement/

如果目录已经存在，创建新的唯一目录，不覆盖历史成果。

子目录：

P401_source_mechanism_audit/

P402_batch_order_numerical_consistency/

P403_physical_evaluation_budget/

P404_adaptive_batch_memory/

P405_strong_baseline_confirmation/

P406_final_algorithm_and_thesis/

---

# 十二、执行纪律

1. C2 永远作为第一创新点。
2. B 是本轮唯一主要研究方向。
3. 不再寻找新的第二创新点。
4. 不修改原始 P96 物理目标。
5. 不修改原始有限差分公式。
6. 不修改差分步长。
7. 不放宽 L-BFGS-B 收敛条件。
8. 不忽略 maxfun 语义。
9. 不将外层批量调用次数当作物理评价次数。
10. 不将工作数组估算减少当作进程 RSS 下降。
11. 不将数值微小差异直接认定为结构错误。
12. 不将 CIF 字节差异直接认定为几何结构差异。
13. 不隐藏失败和超时。
14. 不用旧测试集调参。
15. 不把 P370/P400 历史持出结构重新用于开发。
16. 不将普通 NumPy 向量化重新命名为 B。
17. 不将普通批量计算包装成原创算法。
18. 必须说明内部浮点运算和归约顺序的具体作用。
19. 必须区分数学等价、浮点一致和轨迹一致。
20. 未执行实验标记 NOT_RUN。
21. 数据不足标记 DATA_BLOCKED。
22. 证据不足标记 INCONCLUSIVE。
23. 不伪造 GPU 实验。
24. 不覆盖历史文件。
25. 不解封 P146 Final。
26. 不因为某个扩展失败而放弃已经通过的原始 B。
27. 如果新扩展没有超过原始 B，保留原始 B，不强行加入论文。
28. P406 完成后冻结算法定义，进入论文定稿。

---

# 十三、立即执行顺序

第一步：

读取 P352、P370、P400 的完整 B 源码和实验收据。

第二步：

完成 P401，明确 B 的真实浮点执行机制。

第三步：

完成 P402，研究 Batch Size、扰动顺序、归约顺序和求解轨迹之间的关系。

第四步：

完成 P403，完善物理评价预算控制和异常处理。

第五步：

完成 P404，研究自适应批量和内存约束执行。

第六步：

完成 P405，使用新的开发和独立测试结构开展公平对照。

第七步：

完成 P406，冻结最终算法、伪代码、正确性分析和论文第四章。

不需要每个小实验等待人工确认。

但是必须尊重正确性门、预算门和独立测试门。

如果某个优化扩展没有收益，及时停止，不影响原始 B。

**最终目标：将 B 从已经具有 10%–12% 完整 P96 加速证据的工程实现，进一步完善为一套具有明确保序执行机制、确定性梯度恢复和物理评价预算控制的数值计算算法，并形成可直接用于硕士论文的完整第二创新点。**