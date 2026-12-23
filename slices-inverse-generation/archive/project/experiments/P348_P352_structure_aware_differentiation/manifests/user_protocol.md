# P348–P352：Stage 2 结构感知求导与数值优化算法研究

## 一、研究目标

项目根目录：

@PROJECT_ROOT@/

研究主题：

Structure-aware Numerical Differentiation and Efficient Crystal Reconstruction。

中文：

面向晶体结构重建的结构感知数值求导与高效优化算法。

基础系统：

MatterGPT + SLICES + C2 + P96 + D4。

本轮目标：

研究 P96 Stage 2 几何拟合目标的数值差分成本，寻找能够减少目标函数评价次数、提高梯度计算效率、保持几何正确性并改善完整 P96 重建时间的算法。

核心研究问题：

**能否利用 Stage 2 几何拟合目标的数学结构和变量依赖关系，减少数值差分评价次数，而不改变原始优化目标及最终重建结果？**

本轮重点研究：

1. Stage 2 目标函数的数学结构。
2. Residual 与优化变量之间的依赖关系。
3. Jacobian 是否具有稀疏结构。
4. 是否能够使用 Graph Coloring 减少有限差分次数。
5. 是否能够推导解析 Jacobian。
6. 是否能够使用自动微分。
7. 是否能够向量化批量计算数值差分。
8. 是否能够采用解析与数值差分混合求导。
9. 求导加速能否转化为 L-BFGS-B 和完整 P96 的真实收益。

不预设任何一种方法一定有效。

---

# 二、论文贡献冻结

### 第一创新点

C2：基于动态周期拓扑状态的 SLICES 自回归约束解码算法。

永久保留，不得修改。

### 系统模块

D4：质量过滤与 MaxMin 候选选择。

保留原有定位。

### 重建工程优化

D01：保序根路径共享。

保留为已经验证的工程优化。

### 历史强基线

- 原始 P96。
- P6 稠密路径复用。
- D01 保序根路径共享。

所有新方法必须超过适用的最强公平基线。

不能把 D01 的收益重复归因给新算法。

---

# 三、P343–P347 历史结果必须继承

P347 已确认：

GFN-FF 存在独立单点接口，可以同时返回：

- 能量。
- 解析梯度。
- 应力。

但是 P96 使用 GFN-FF 构建角键目标，Stage 2 优化的是几何拟合目标。

因此 GFN-FF 的解析梯度不能直接替代 Stage 2 的数值差分。

历史 Stage 2 目标评价：

| 类型 | 次数 |
|---|---:|
| 数值差分扰动 | 49,853 |
| 梯度基点 | 1,100 |
| 总计 | 50,953 |

六条插桩复跑中，数值差分约占 Stage 2 耗时的 97.34%。

历史精确缓存仅确认 49 次可以直接复用的重复评价。

晶胞度量 Euler 原型：

- 每次梯度少评价一个变量。
- 相对 D01，总目标调用从 13,026 增至 13,844。
- 完整耗时增加 0.45%。
- 95% CI：[-1.76%, +5.50%]。
- 6 条请求中 5 份 CIF 字节发生变化。
- 只有 3 份通过固定结构匹配。

裁决 STOP。

本轮不得重复 Euler 方案。

---

# 四、P348：Stage 2 目标函数数学审计

这是本轮最重要的阶段。

在编写任何新求导算法之前，必须把 Stage 2 的实际目标函数完整还原出来。

## 4.1 读取真实源码

读取：

P96 原始实现。

P337 的瓶颈分析。

P340 的 L-BFGS-B 分析。

P347 的目标函数与梯度分析。

必须从真实源码确定：

- Stage 2 的入口。
- 目标函数。
- 优化变量。
- Residual。
- 权重。
- 约束。
- 晶胞变换。
- 周期边处理。
- 目标函数评价过程。
- 数值差分实现。

不得根据函数名称或论文描述推测公式。

## 4.2 数学定义

尝试将实际目标函数表示为：

\[
L(x)=\sum_{i=1}^{m}w_i\rho_i(r_i(x))
\]

如果实际目标并非上述形式，使用真实数学表达式。

其中：

- x：Stage 2 优化变量。
- r_i：第 i 个几何拟合残差。
- w_i：实际权重。
- ρ_i：实际使用的残差损失函数。

明确：

1. 优化变量维度 n。
2. Residual 数量 m。
3. 每个 Residual 的数学含义。
4. 每个 Residual 依赖哪些变量。
5. 变量上下界。
6. 变量单位。
7. 变量变换。
8. 周期坐标和笛卡尔坐标关系。
9. 晶胞参数如何进入目标函数。
10. 哪些操作具有非连续性。

如果存在不同类型的 Residual，分别定义。

## 4.3 变量依赖审计

建立变量与 Residual 的依赖矩阵：

\[
S_{ij}=
\begin{cases}
1,&r_i\text{ 依赖 }x_j\\
0,&\text{存在数学依据证明不依赖}
\end{cases}
\]

不能因为某次数值扰动产生的导数很小，就直接将其认定为结构零。

必须通过数学表达式或源码依赖关系确认。

输出：

- P348_Stage2_Objective_Mathematics.md
- P348_Optimization_Variables.csv
- P348_Residual_Definition.csv
- P348_Variable_Dependency_Matrix.csv
- P348_Objective_Call_Accounting.csv
- P348_GO_STOP_Decision.md

---

# 五、P349：Jacobian 稀疏性与结构分析

## 5.1 研究问题

如果 Stage 2 的 Residual 只依赖部分几何变量，那么 Jacobian 可能存在稀疏结构。

定义：

\[
J_{ij}=\frac{\partial r_i}{\partial x_j}
\]

研究：

- Jacobian 非零元素比例。
- 每个 Residual 的依赖变量数量。
- 每个变量影响的 Residual 数量。
- Jacobian 的块结构。
- 周期图局部性。
- 晶胞变量引入的全局耦合。

必须区分：

原子局部变量依赖。

晶胞全局变量依赖。

周期边局部依赖。

全局几何拟合项。

不能假设周期图一定产生稀疏 Jacobian。

## 5.2 Graph Coloring

如果 Jacobian 存在可认证稀疏结构，研究 Column Coloring。

对于两个变量列，如果它们不共享任何 Residual 行，就允许同一组扰动。

这样一次批量扰动可以恢复多个 Jacobian 元素。

候选方法：

- Naive Finite Difference。
- Central Finite Difference。
- Sparse Finite Difference。
- Graph Coloring Finite Difference。
- Block Coloring。

必须严格证明分组扰动不会发生导数混淆。

## 5.3 稀疏模式正确性

使用多个独立结构进行验证。

采用：

- 随机方向扰动。
- 单变量扰动。
- 多变量组合扰动。
- 不同步长。
- 接近变量边界的测试。

重点检查：

是否存在被误判为零的非零 Jacobian 元素。

对于周期图变量，还必须检查：

- 周期镜像。
- 多重边。
- 自镜像边。
- 晶胞变化。
- 坐标变换。

## 5.4 理论评价

如果原始有限差分需要约 n 次扰动：

分析 Coloring 后需要多少次扰动。

记录：

\[
C_{\mathrm{FD}}=n
\]

\[
C_{\mathrm{Coloring}}=\chi(G_c)
\]

其中 χ 为依赖冲突图的颜色数量。

必须把构建依赖图和 Coloring 的成本计入总成本。

如果 Jacobian 接近稠密，或者 Coloring 后所需扰动次数没有明显下降，及时 STOP 稀疏差分路线。

## 5.5 P349 输出

- P349_Jacobian_Sparsity.md
- P349_Jacobian_Pattern.csv
- P349_Conflict_Graph.csv
- P349_Coloring_Results.csv
- P349_Sparsity_Correctness.csv
- P349_Evaluation_Count_Estimate.md
- P349_GO_STOP_Decision.md

---

# 六、P350：解析求导、自动微分与高效差分原型

本阶段对多个求导方案进行独立比较。

不能只实现一个方法就宣布成功。

## 6.1 方法 A：解析 Jacobian

如果 Stage 2 Residual 存在可推导的解析表达式，尝试推导：

\[
J(x)=\frac{\partial r(x)}{\partial x}
\]

对于平方残差目标：

\[
L(x)=r(x)^TWr(x)
\]

若 W 对称且与 x 无关：

\[
\nabla L(x)=2J(x)^TWr(x)
\]

如果实际损失或权重不同，必须推导对应的真实公式。

实现要求：

- 解析 Jacobian。
- 解析 Gradient。
- 必要的稀疏矩阵表示。
- 与原始目标函数保持一致。

不能为了推导方便修改原始目标。

## 6.2 方法 B：Sparse Graph Coloring Finite Difference

如果 P349 证明 Jacobian 稀疏：

实现：

- 结构稀疏模式。
- Conflict Graph。
- Coloring。
- 分组扰动。
- Jacobian 重建。

对比：

- 原始逐变量差分。
- Central Difference。
- Coloring Forward Difference。
- Coloring Central Difference。

记录函数评价次数与导数误差。

## 6.3 方法 C：自动微分

检查 Stage 2 的所有算子是否能够支持自动微分。

候选：

- PyTorch Autograd。
- JAX。
- 适用的 C++ AD。
- Custom VJP。
- Custom JVP。

必须逐项审计：

- 第三方库调用。
- NumPy 操作。
- C++ 扩展。
- 离散邻居关系。
- 周期镜像选择。
- 不可微分操作。
- 分支判断。
- 变量边界。

如果只对部分可微函数能够使用 AD，必须明确边界。

不能把离散邻居搜索错误地当作普通连续可微函数。

## 6.4 方法 D：向量化有限差分

研究一次计算多个变量扰动。

例如：

\[
X_{\mathrm{batch}}
=
[x+h e_1,\ldots,x+h e_n]
\]

如果目标函数可以批量执行，比较：

- 串行差分。
- NumPy Vectorization。
- 批量 C++ 计算。
- 多进程计算。
- GPU 批量计算（只有实际有收益才做）。

必须计入：

- 批量构建成本。
- 内存峰值。
- 线程调度。
- 数据复制。
- CPU/GPU 传输。

## 6.5 方法 E：解析与数值混合求导

如果只有部分 Residual 能够解析求导，研究：

\[
J=J_{\mathrm{analytic}}+J_{\mathrm{numeric}}
\]

其中两个部分必须对应不同的变量依赖项，避免重复或遗漏。

例如：

- 已知几何距离项使用解析导数。
- 黑盒残差使用有限差分。
- 周期变换部分单独验证。

必须保证完整梯度与原始目标一致。

## 6.6 方法 F：自适应差分步长

根据变量尺度和局部数值稳定性选择差分步长。

研究：

- Fixed Step。
- Relative Step。
- Variable-scaled Step。
- Central Step。
- Boundary-aware Step。

必须同时报告梯度误差和求解收敛结果。

不能只以减少目标评价次数作为成功。

## 6.7 统一梯度正确性验证

所有求导方法必须与独立高精度参考比较。

使用：

Gradient Relative Error：

\[
E_g=
\frac{\|g-g_{\mathrm{ref}}\|_2}
{\max(\|g_{\mathrm{ref}}\|_2,\epsilon)}
\]

Gradient Cosine：

\[
C_g=
\frac{g^Tg_{\mathrm{ref}}}
{\|g\|_2\|g_{\mathrm{ref}}\|_2}
\]

Random Directional Derivative：

\[
d^Tg(x)
\approx
\frac{L(x+\epsilon d)-L(x-\epsilon d)}
{2\epsilon}
\]

还要检查：

- 每变量梯度误差。
- 边界变量。
- 不同晶胞尺度。
- 不同结构复杂度。
- 极端几何。
- 接近收敛的结构。

参考梯度不能直接使用未经验证的原始数值差分结果。

必要时使用更高精度、多步长中心差分建立独立参考。

## 6.8 P350 输出

- P350_Analytic_Jacobian.md
- P350_Sparse_FD_Implementation.md
- P350_Autodiff_Compatibility.md
- P350_Vectorized_FD.md
- P350_Hybrid_Differentiation.md
- P350_Adaptive_Step_Results.csv
- P350_Gradient_Accuracy.csv
- P350_Evaluation_Cost.csv
- P350_GO_STOP_Decision.md

---

# 七、P351：L-BFGS-B 集成与完整 P96 公平比较

这是判断求导算法是否具有真实收益的关键阶段。

## 7.1 实验臂

建立：

B0：原始 P96 数值差分。

B1：D01 + 原始数值差分。

B2：P6 + 原始数值差分。

B3：D01 + Graph Coloring（如果适用）。

B4：D01 + 解析 Jacobian（如果适用）。

B5：D01 + 自动微分（如果适用）。

B6：D01 + 向量化差分（如果适用）。

B7：D01 + 混合求导（如果适用）。

B8：D01 + 最佳求导方案。

不适用的方法标记 NOT_APPLICABLE，不得强行实现。

## 7.2 优化器公平性

所有方法使用：

- 相同初始变量。
- 相同初始几何。
- 相同晶胞。
- 相同目标函数。
- 相同变量边界。
- 相同 L-BFGS-B 配置。
- 相同收敛条件。
- 相同线搜索参数。
- 相同最大迭代预算。

禁止：

- 放宽 ftol。
- 放宽 gtol。
- 降低 maxiter。
- 跳过线搜索。
- 忽略失败结构。
- 更换目标函数。

如果新的梯度实现存在浮点顺序差异，允许在数值误差范围内比较，但必须同时通过几何和结构等价性检查。

## 7.3 SciPy Objective/Jacobian 接口

检查当前实际 SciPy 版本。

如果接口支持在同一次 fun 调用中返回 Objective 和 Jacobian，研究是否可以减少重复基点计算。

必须确认：

- Objective 与 Gradient 来自同一个 x。
- 返回值顺序正确。
- 优化器接口兼容。
- 缓存不会造成不同 x 的结果混用。

不能仅通过共享函数名宣称实现联合计算。

## 7.4 主要性能指标

Stage 2：

- 目标函数评价次数。
- 梯度评价次数。
- 数值差分扰动次数。
- 线搜索次数。
- 迭代次数。
- 单次梯度时间。
- Stage 2 总耗时。

完整 P96：

- 总重建时间。
- P50/P95。
- 成功率。
- CIF 合理率。
- 每个成功 CIF 的平均成本。
- CPU 峰值内存。
- GPU 时间（适用时）。

## 7.5 正确性和质量护栏

必须比较：

- 最终目标函数值。
- 最终坐标。
- 晶胞参数。
- 最大几何误差。
- 几何合法性。
- CIF 输出。
- 结构等价。
- 失败与超时情况。

不能只比较 CIF 字节。

需要区分：

文件字节一致。

数值坐标一致。

结构等价。

几何质量一致。

如果不同方法产生不同浮点执行顺序，必须给出合理数值误差界。

## 7.6 收益门槛

候选方法至少满足：

- 梯度计算成本下降 30%；或
- Stage 2 总耗时下降 15%；或
- 完整 P96 总耗时下降 8%–10%。

同时：

- 收敛率不退化。
- CIF 合理率不退化。
- 几何质量通过。
- 不增加明显失败率。
- 相对最强公平基线有独立收益。

如果仅减少梯度评价次数，但总目标调用次数增加，不能放行。

## 7.7 P351 输出

- P351_Solver_Comparison.csv
- P351_Gradient_Comparison.csv
- P351_Objective_Evaluation_Count.csv
- P351_Convergence_Results.csv
- P351_Geometry_Comparison.csv
- P351_Full_P96_Runtime.csv
- P351_Paired_Effects.csv
- P351_GO_STOP_Decision.md

---

# 八、P352：独立确认与最终第二创新点裁决

本阶段只确认 P351 中通过 Pilot 的候选。

如果没有候选通过：

直接生成完整负结果报告。

## 8.1 独立数据

优先使用未参与以下环节的独立结构：

- 算法设计。
- 参数调整。
- 梯度实现调试。
- 求导步长选择。
- 优化器配置选择。

如果历史 P341 的 64 条独立确认请求仍然没有被使用：

先核对数据身份、封存状态和之前的使用范围。

只有确认未泄漏且符合当前研究协议，才能申请使用。

P146 Final 的 160 个封存组成始终保持封存。

如果独立数据不足：

进行功效分析并标记 INCONCLUSIVE。

## 8.2 独立测试规模

建议：

- 至少 64 个独立结构。
- 按结构复杂度分层。
- 包含快、慢和失败结构。
- 不允许只选择容易收敛的结构。

如果算法是确定性的，重点使用独立结构和配对测试。

如果存在随机初始化或随机求导策略，使用多个独立 Seed。

## 8.3 强基线

保留：

- 原始 P96。
- P6。
- D01。
- 最佳新求导算法。
- D01 + 新求导算法（有明确组合依据时）。

## 8.4 统计分析

主要终点：

独立结构上的完整 P96 重建耗时。

辅助指标：

- Stage 2 耗时。
- 目标函数评价次数。
- 梯度计算次数。
- 收敛率。
- 几何误差。
- CIF 合理率。
- P95。
- 每个成功 CIF 的成本。

采用结构级配对 Bootstrap 计算 95% CI。

不能把单个结构的多次函数调用当成独立统计样本。

## 8.5 最终裁决

GO：

- 独立算法机制。
- 梯度正确性。
- 超过最强公平基线。
- 完整 P96 实际收益。
- 独立确认通过。
- 几何质量护栏通过。

CONDITIONAL_GO：

存在正向 Pilot，但原创性或独立确认尚有缺口。

ENGINEERING_ONLY：

性能有改善，但只是已有解析梯度、自动微分、普通向量化或成熟稀疏差分的工程应用。

STOP：

无实际收益或没有独立算法机制。

DATA_BLOCKED：

数据不足。

IMPLEMENTATION_BLOCKED：

求导实现存在错误。

BUDGET_LIMITED：

预算不足。

INCONCLUSIVE：

证据不足。

## 8.6 论文建议

第一创新点：

C2 动态周期拓扑约束解码。

第二创新点：

只有通过独立验证的求导或数值优化算法才能确定。

D4：

系统候选选择模块。

D01：

重建工程优化。

如果没有第二创新点：

明确裁决 SECOND_CONTRIBUTION_NOT_FOUND。

不能为了论文结构强行包装。

---

# 九、P348–P352 的资源预算

GPU 总预算上限：

8 GPU·h。

| 阶段 | GPU·h |
|---|---:|
| P348 数学审计 | 0 |
| P349 Jacobian 分析 | 0 |
| P350 求导原型 | 1 |
| P351 求解器集成 | 3 |
| P352 独立确认 | 4 |
| 合计 | 8 |

优先 CPU。

只有实际发现 GPU 求导或批量计算有明确收益时才使用 GPU。

不得为了消耗 GPU 预算强行迁移 Stage 2。

启动前检查 GPU 使用率、显存和已有进程。

不得抢占其他项目。

不得杀死共享进程。

CPU 时间、GPU 时间和数据传输成本分开记录。

---

# 十、实验目录与交付

根目录：

@PROJECT_ROOT@/experiments/P348_P352_structure_aware_differentiation/

如果目录已经存在，创建新的唯一目录，不覆盖历史文件。

子目录：

P348_stage2_objective_audit/

P349_jacobian_sparsity_analysis/

P350_derivative_implementations/

P351_lbfgsb_integration/

P352_independent_confirmation/

最终交付：

1. P352_README.md
2. P352_Stage2_Objective_Mathematics.md
3. P352_Optimization_Variable_Manifest.csv
4. P352_Residual_Definition.csv
5. P352_Jacobian_Sparsity_Analysis.md
6. P352_Conflict_Graph.csv
7. P352_Graph_Coloring_Results.csv
8. P352_Analytic_Jacobian_Results.csv
9. P352_Autodiff_Results.csv
10. P352_Vectorized_FD_Results.csv
11. P352_Hybrid_Differentiation_Results.csv
12. P352_Gradient_Accuracy.csv
13. P352_Objective_Evaluation_Count.csv
14. P352_LBFGSB_Convergence_Results.csv
15. P352_Geometry_Quality.csv
16. P352_Full_P96_Runtime.csv
17. P352_Paired_Effects.csv
18. P352_Independent_Confirmation.csv
19. P352_Compute_Cost_Summary.md
20. P352_Literature_Novelty_Audit.md
21. P352_Claim_Evidence_Matrix.md
22. P352_Second_Contribution_Ranking.md
23. P352_Thesis_Recommendation.md
24. P352_GO_STOP_Decision.md
25. P352_Next_20_Directions_Registry.csv
26. SHA256SUMS

保存：

- 原始源码。
- 新算法源码。
- 配置。
- 数值差分记录。
- 梯度验证数据。
- 优化器日志。
- CIF。
- 失败记录。
- 性能结果。
- 统计脚本。
- 环境信息。
- 相关论文。

所有 SHA256 必须校验。

不得伪造结果或路径。

---

# 十一、执行纪律

1. 第一创新点 C2 不变。
2. D4 保持系统模块定位。
3. D01 保持工程优化定位。
4. 不把 GFN-FF 解析梯度直接当成 Stage 2 梯度。
5. 不重复 Euler 方法。
6. 不修改原始优化目标。
7. 不放宽收敛阈值。
8. 不忽略失败和超时。
9. 不把目标函数调用次数减少等同于整体加速。
10. 不把解析求导或自动微分的普通实现直接包装为原创。
11. 不把局部求导加速等同于完整 P96 加速。
12. 不把数值一致性等同于物理质量已经验证。
13. 不把 CPU 结果冒充 GPU 实测。
14. 不使用开发数据进行独立确认。
15. 未执行实验标记 NOT_RUN。
16. 硬件不足标记 HARDWARE_BLOCKED。
17. 数据不足标记 DATA_BLOCKED。
18. 预算不足标记 BUDGET_LIMITED。
19. 一个方向失败后继续其他方向。
20. 如果所有方法失败，允许下一轮寻找全新 20 个算法方向。

---

# 十二、立即执行顺序

第一步：

读取 P347 完整源码、Stage 2 目标函数和优化器调用记录。

第二步：

完成 P348 数学定义，明确每个 Residual 和优化变量。

第三步：

完成 P349 Jacobian 稀疏性及 Coloring 分析。

第四步：

完成 P350 解析求导、自动微分、稀疏差分和向量化原型。

第五步：

完成 P351 L-BFGS-B 集成及完整 P96 对照。

第六步：

只有通过 Pilot 的方法才能进入 P352 独立确认。

第七步：

生成完整研究报告和下一批研究方向登记表。

不需要每个阶段等待人工确认。

如果发现 Jacobian 不稀疏，及时停止 Coloring 路线。

如果目标函数无法自动微分，停止不兼容的 AD 路线。

如果解析导数与参考梯度不一致，不得进入完整重建。

如果求导成本降低但整体优化时间没有改善，不能放行。

**最终目标：在不改变 P96 原始几何拟合目标和收敛标准的前提下，利用 Stage 2 的真实数学结构，提出一项能够减少数值差分成本、保持梯度正确性、改善完整晶体重建效率的独立算法。**