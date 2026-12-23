# P381–P386：S01 工作量感知异构调度与晶体重建系统优化

## 一、研究目标

项目根目录：

@PROJECT_ROOT@/

研究主题：

Workload-Aware Heterogeneous Scheduling for Crystal Reconstruction Pipelines。

中文：

面向晶体结构重建流水线的工作量感知异构任务调度算法。

基础系统：

MatterGPT + SLICES + C2 + P96 + D4。

本轮目标：

研究不同晶体结构在 P96 重建过程中的计算成本差异，设计一种能够感知任务工作量、执行阶段和异构资源约束的动态调度算法。

重点解决：

1. 不同晶体重建任务的计算成本差异。
2. GFN-FF、L-BFGS-B、NequIP 等阶段的资源需求差异。
3. 静态 FIFO 和简单任务排序的不足。
4. CPU/GPU/内存资源之间的竞争。
5. 不同任务执行时间的不确定性。
6. 长任务对批量重建 Makespan 的影响。
7. 任务队列积压与资源空闲之间的矛盾。
8. 如何在固定计算预算下提高合格唯一 CIF 的产出。

本轮必须进行真实异步执行实验。

**不能只使用历史耗时进行离线排序模拟，然后将结果描述为真实调度收益。**

允许在已有 SPT、Backpressure、Work-Stealing 等方法基础上进行改进。

不要求完全原创，但必须明确新增调度机制和实际收益。

---

# 二、论文研究框架冻结

## 2.1 第一创新点

C2：基于动态周期拓扑状态的 SLICES 自回归约束解码算法。

永久保留。

不允许修改或替换。

## 2.2 系统模块

D4：质量过滤与 MaxMin 候选选择。

保持原有定位。

## 2.3 已有工程优化

保留：

- D01：保序根路径共享。
- 有序 FP64 批量差分。
- SIMD 约束计算。
- 其他已验证的工程优化。

本轮不得重复计算上述方法的收益。

所有调度对照必须使用相同的 P96 重建实现。

建议使用已经验证的 D01 + 有序 FP64 批量差分作为固定重建流水线，但必须先确认二者组合具有一致的结果和稳定实现。

如果组合尚未完成验证，则选择一个冻结版本，在所有调度实验臂中统一使用。

不能让某个调度实验臂使用更快的重建算法，而其他实验臂使用原始 P96。

## 2.4 历史研究必须读取

重点：

P167–P173：异构流水线调度。

P312：Backpressure 调度。

P375：S01 初步工作量调度。

P370：历史研究成果再审计。

实际路径：

@PROJECT_ROOT@/experiments/

必须检查实际存在的目录和源码。

---

# 三、P381：S01 工作量预测与真实资源需求审计

本阶段首先建立真实的任务成本模型。

不能直接把原子数当成完整计算成本。

## 3.1 历史数据读取

读取：

- P337 P96 Bottleneck Analysis。
- P342 P96 Runtime Results。
- P347 Objective Function Profile。
- P352 Paired Effects。
- P357 GFN-FF Profile。
- P362 NequIP Profile。
- P375 S01 初步实验。
- P370 历史重建请求和耗时记录。

检查：

每个结构的：

- 原子数量。
- SLICES Token 数量。
- 周期边数量。
- 角键数量。
- 周期秩。
- 多重边数量。
- 晶胞规模。
- 结构复杂度。
- GFN-FF 初始化时间。
- GFN-FF 目标构建时间。
- L-BFGS-B 时间。
- NequIP 时间。
- CIF 输出时间。
- 总重建时间。
- 峰值内存。
- 成功与失败状态。

不得使用未实际记录的字段填充历史数据。

## 3.2 真实工作量分析

分析不同结构的 P96 时间分布。

至少建立以下分组：

A. 小原子数、短运行时间。

B. 小原子数、长运行时间。

C. 大原子数、短运行时间。

D. 大原子数、长运行时间。

E. 高角键数量结构。

F. 高周期边数量结构。

G. 历史慢收敛结构。

H. 历史失败和超时结构。

特别研究：

原子数量是否能够预测总重建时间？

角键数量是否能够预测 GFN-FF 初始化时间？

历史运行时间是否能够预测相同结构族的后续运行成本？

NequIP 图规模是否能预测模型前向成本？

L-BFGS-B 的变量维度和历史迭代次数是否能够预测剩余求解时间？

必须报告相关性和预测误差。

不能只挑选相关性最高的特征。

## 3.3 分阶段成本预测

建立每个重建任务的阶段成本向量：

c_j = [c_{j,1}, c_{j,2}, ..., c_{j,m}]

其中各阶段必须对应 P96 实际存在的计算步骤。

例如：

- GFN-FF 初始化。
- 几何拟合。
- L-BFGS-B。
- NequIP 精修。
- CIF 验证。

每个阶段分别估计：

- CPU 时间。
- GPU 时间。
- CPU 内存需求。
- GPU 显存需求。
- Worker 占用。
- 预计运行时间。

如果某阶段不使用 GPU，则 GPU 需求为零。

不能将历史总耗时简单拆分为阶段成本。

## 3.4 工作量预测模型

比较：

B0：固定平均成本。

B1：原子数量线性模型。

B2：原子数 + 周期边数。

B3：多特征回归模型。

B4：Gradient Boosting 或其他适合小样本的预测模型。

B5：阶段条件化成本预测模型。

B6：在线残差校正模型。

优先选择简单、可解释的方法。

不要为了预测精度使用过度复杂的模型。

特别要求：

训练集、验证集和测试集必须按结构等价类划分。

同一个结构的不同 SLICES 表示不能跨集合。

不能使用任务完成后才知道的信息作为初始调度特征。

允许任务执行过程中使用已完成阶段的真实耗时更新剩余工作量预测。

## 3.5 预测误差

报告：

- MAE。
- RMSE。
- Median Absolute Error。
- P90/P95 误差。
- 低估比例。
- 高估比例。
- 不同结构规模的误差。
- 不同 P96 阶段的误差。

重点研究低估成本的风险：

如果调度器严重低估一个任务的成本，可能导致资源分配错误。

因此需要考虑预测不确定性。

可以输出：

预测均值。

预测上界。

置信区间或分位数。

不能把预测均值当作精确执行时间。

## 3.6 P381 输出

- P381_Task_Manifest.csv
- P381_P96_Cost_Analysis.md
- P381_Stage_Cost_Profile.csv
- P381_Workload_Feature_Analysis.csv
- P381_Cost_Prediction_Results.csv
- P381_Prediction_Error.csv
- P381_Resource_Requirement_Profile.csv
- P381_GO_STOP_Decision.md

---

# 四、P382：S01 动态工作量感知异构调度算法

本阶段实现新的调度算法。

## 4.1 研究问题

传统 FIFO 根据提交顺序执行。

SPT 根据预计运行时间排序。

Backpressure 根据队列长度或在途任务数量控制任务进入。

这些方法各有优点，但可能没有同时考虑：

- P96 不同阶段的计算成本。
- CPU/GPU 资源需求。
- 内存限制。
- 长任务和短任务混合。
- 任务阶段之间的资源变化。
- 运行过程中成本预测误差。
- 不同 Worker 的实际执行能力。

本轮研究：

**能否将分阶段工作量预测、异构资源匹配和动态在途控制结合起来，设计适用于晶体重建流水线的在线调度策略？**

## 4.2 调度器输入

每个任务 j：

- 结构特征。
- 预计阶段耗时。
- 预计 CPU 需求。
- 预计 GPU 需求。
- 预计内存。
- 当前阶段。
- 已消耗时间。
- 预计剩余工作量。
- 预测不确定性。

系统资源：

- 可用 CPU 核数。
- CPU 内存。
- GPU 数量。
- GPU 显存。
- 当前 Worker 状态。
- 当前在途任务。
- 阶段等待队列。

## 4.3 调度器核心设计

建议研究以下四个组成部分。

### A. 分阶段工作量预测

不只预测整个 P96 总耗时。

而是分别预测：

\hat c_{j,s}

其中：

j 表示任务。

s 表示 P96 执行阶段。

任务执行完一个阶段后，使用真实耗时更新剩余阶段成本预测。

### B. 异构资源可行性检查

为每个 Worker 建立资源向量：

R_w = [CPU, GPU, RAM, VRAM]

任务需求：

D_{j,s} = [CPU, GPU, RAM, VRAM]

只有满足资源约束时才能启动任务：

D_{j,s} <= R_w^{available}

资源不满足时不能超额分配。

特别注意：

CPU 线程数和 BLAS/OpenMP 线程数必须统一管理，避免嵌套线程过度订阅。

### C. 动态优先级

研究任务优先级：

Priority(j,s) = f(
预测剩余工作量,
预测不确定性,
资源匹配,
队列等待时间,
当前阶段
)

可以从以下策略开始：

1. 最短剩余工作量优先。
2. 阶段成本感知。
3. 资源适配优先。
4. 不确定性惩罚。
5. Aging 防止长任务饥饿。

不能直接使用一个未经验证的复杂公式。

必须进行消融。

### D. 动态 Backpressure

根据：

- 当前 CPU 队列。
- GPU 队列。
- RAM 占用。
- GPU 显存。
- 活跃任务数。
- 后续阶段预计资源需求。

决定是否允许新任务进入流水线。

与固定队列长度不同，研究按预计剩余工作量和资源占用决定在途任务上限。

必须避免：

- 队列无限增长。
- GPU 等待 CPU。
- CPU 等待 GPU。
- 长任务永久得不到执行。
- 内存过量分配。

## 4.4 推荐的算法执行流程

1. 收到新的重建任务。
2. 提取已知结构特征。
3. 预测各阶段工作量。
4. 预测资源需求。
5. 检查当前 Worker 和资源。
6. 计算候选任务优先级。
7. 选择可执行任务。
8. 分配 Worker。
9. 执行当前 P96 阶段。
10. 收集实际耗时和资源使用。
11. 更新成本预测。
12. 进入下一阶段队列。
13. 动态更新 Backpressure。
14. 任务完成后释放资源。

执行必须是真实异步的。

不能通过预先计算所有任务耗时后进行离线排序，代替在线调度。

## 4.5 安全性

所有任务必须最终得到处理。

不能为了提高吞吐而丢弃慢任务。

不能改变 P96 计算内容。

不能跳过 NequIP。

不能降低收敛阈值。

不能根据预测失败概率随意删除结构。

失败结构仍然计入结果统计。

## 4.6 P382 输出

- P382_S01_Algorithm.md
- P382_Scheduler_Architecture.md
- P382_Workload_Predictor.py
- P382_Resource_Allocator.py
- P382_Online_Scheduler.py
- P382_Backpressure_Controller.py
- P382_Scheduling_Trace.csv
- P382_GO_STOP_Decision.md

---

# 五、P383：真实异步执行与强基线对照

本阶段必须进行真正的 P96 异步重建。

这是本轮最重要的实验。

## 5.1 实验环境

启动前检查：

- CPU 核数。
- CPU 频率。
- NUMA。
- CPU 内存。
- GPU 型号。
- GPU 空闲显存。
- 当前 GPU 进程。
- NequIP 实际执行设备。
- BLAS/OpenMP 线程数。
- P96 Worker 配置。

不能抢占其他项目。

不能杀死共享进程。

如果 GPU 不可用，先完成真实 CPU 异步调度实验。

不得将 CPU 实验描述为 CPU/GPU 异构实测。

## 5.2 强基线

建立以下实验臂：

B0：FIFO。

按照任务到达顺序执行。

B1：固定容量 Backpressure。

使用固定最大在途任务数和固定队列容量。

B2：按原子数排序。

使用原子数作为工作量代理。

B3：按历史运行时间排序。

使用可用历史成本估计。

B4：SPT。

按照预计总运行时间从短到长排序。

B5：LPT。

按照预计总运行时间从长到短排序。

B6：资源感知贪心调度。

只考虑资源匹配，不使用动态成本更新。

B7：S01 完整算法。

使用阶段工作量预测、资源匹配、动态更新和 Backpressure。

所有实验臂必须使用相同：

- P96 版本。
- D01。
- 有序 FP64 批量差分配置。
- GFN-FF 参数。
- NequIP Checkpoint。
- 收敛阈值。
- Worker 资源。
- 输入结构集合。

如果 D01 与有序 FP64 组合未经确认，统一使用相同的冻结版本，不得在不同实验臂间切换。

## 5.3 真实异步要求

任务提交后立即进入调度队列。

各 Worker 独立执行任务。

任务完成一个阶段后，更新状态并进入下一阶段队列。

调度器必须根据实时资源和队列状态做出决定。

记录：

- Task Submit Time。
- Queue Enter Time。
- Dispatch Time。
- Stage Start Time。
- Stage Finish Time。
- Resource Allocation。
- Resource Release。
- Task Finish Time。

不能只记录每个任务最终耗时。

必须保留完整事件日志。

## 5.4 冷启动和缓存

分别测试：

Cold Run。

Warm Run。

不能只使用热缓存结果。

所有实验臂必须采用一致缓存策略。

## 5.5 输入顺序

至少使用：

1. 原始输入顺序。
2. 随机输入顺序。
3. 小任务优先混合顺序。
4. 长短任务交错顺序。
5. 高资源需求任务混合顺序。

输入顺序不能只为 S01 特别优化。

## 5.6 主要指标

主要终点：

**固定资源和固定任务集合下的完整批次 Makespan。**

同时统计：

1. 合理唯一 CIF/min。
2. CIF/min。
3. P96 完成率。
4. P50/P95 单任务延迟。
5. 队列等待时间。
6. GPU Idle Time。
7. CPU 利用率。
8. GPU 利用率。
9. 峰值 RSS。
10. 峰值 VRAM。
11. 最大在途任务数。
12. Worker 空闲时间。
13. 调度器自身开销。
14. 超时率。
15. 失败率。
16. 长任务等待时间。

所有失败和超时必须计入分母。

不能通过延迟处理困难任务制造漂亮的平均延迟。

## 5.7 质量正确性

调度算法不得改变单个任务的 P96 计算。

比较：

- CIF。
- 最终坐标。
- 晶胞。
- 几何诊断。
- 求解器终态。
- NequIP 结果。
- 结构等价。

对于确定性执行，优先比较原始结果和 SHA256。

如果存在浮点执行差异，进行数值误差与结构等价比较。

## 5.8 P383 输出

- P383_Async_Benchmark_Protocol.md
- P383_Workload_Manifest.csv
- P383_Scheduling_Trace.csv
- P383_FIFO_Results.csv
- P383_Backpressure_Results.csv
- P383_SPT_LPT_Results.csv
- P383_Resource_Greedy_Results.csv
- P383_S01_Results.csv
- P383_Makespan_Comparison.csv
- P383_Throughput_Comparison.csv
- P383_Resource_Utilization.csv
- P383_Queue_Analysis.md
- P383_GO_STOP_Decision.md

---

# 六、P384：动态资源约束与算法消融

本阶段检查 S01 的收益究竟来自哪个机制。

## 6.1 核心消融

A0：完整 S01。

A1：去掉阶段工作量预测。

A2：去掉资源匹配。

A3：去掉在线成本更新。

A4：去掉动态 Backpressure。

A5：去掉不确定性处理。

A6：去掉任务 Aging。

A7：仅使用 SPT。

A8：仅使用资源感知贪心。

所有消融必须使用相同任务集合和资源。

## 6.2 CPU 资源压力测试

比较：

- 少量 CPU 核。
- 中等 CPU 核。
- 较多 CPU 核。
- 不同 RAM 限制。
- 不同 Worker 数。

检查：

- 线程过度订阅。
- 内存争用。
- CPU 利用率。
- Worker 空闲。
- P95。
- Makespan。

## 6.3 GPU 资源压力测试

只有实际存在 GPU Worker 时才开展。

比较：

- 单 GPU。
- 多 GPU（资源允许时）。
- GPU 显存受限。
- CPU/GPU 混合执行。

如果 NequIP 只能在特定 GPU 上运行，必须将设备限制纳入调度模型。

不能假设所有 P96 阶段都能自由迁移 CPU/GPU。

## 6.4 工作负载泛化

使用不同任务构成：

- 小结构为主。
- 大结构为主。
- 长短混合。
- 复杂角键结构。
- 历史慢收敛结构。
- 包含失败任务。

重点检查 S01 是否只在一种工作负载下有效。

## 6.5 公平资源预算

所有实验臂保持：

- 相同 CPU 核数。
- 相同 GPU 数量。
- 相同内存上限。
- 相同 Worker 资源。
- 相同输入任务。
- 相同 P96 版本。

报告 CPU Core-hours、GPU-hours 和峰值内存。

不能通过给 S01 更多 Worker 制造加速。

## 6.6 饥饿和公平性

检查长任务是否被持续推迟。

报告：

- 最大等待时间。
- P95 等待时间。
- 长任务完成率。
- 任务 Aging 触发次数。
- 资源不足等待次数。

必须保证最终任务完成。

## 6.7 P384 输出

- P384_Ablation_Results.csv
- P384_CPU_Scaling.csv
- P384_GPU_Scaling.csv
- P384_Memory_Pressure.csv
- P384_Workload_Generalization.csv
- P384_Starvation_Analysis.md
- P384_Scheduler_Overhead.csv
- P384_GO_STOP_Decision.md

---

# 七、P385：独立确认

只有 P383/P384 有明确正向结果才进入。

## 7.1 独立工作负载

使用未参与以下环节的任务：

- 成本模型训练。
- 调度参数选择。
- 消融设计。
- 阈值选择。

建议至少使用 64 个独立结构。

如果数据不足：

使用全部可用结构，并进行功效分析。

P146 Final 的 160 个组成继续封存。

不得将同一个晶体的不同 SLICES 等价表示当作独立结构。

## 7.2 配对工作负载

为每个实验臂构建完全相同的任务批次。

保持：

- 输入结构。
- 到达时间。
- 资源。
- Worker 数。
- 缓存策略。
- P96 版本。

改变的只有调度算法。

## 7.3 重复实验

建议：

- 至少 5 组独立工作负载排列。
- 每组至少 3 次重复运行。
- 冷启动与热启动分别统计。

如果资源不足：

优先保证独立结构和配对工作负载，明确降低统计置信度。

不能将同一任务的多个阶段当成独立统计样本。

## 7.4 主要指标

1. Makespan。
2. 合理唯一 CIF/min。
3. 每个成功 CIF 的计算成本。
4. P95 延迟。
5. CPU/GPU 利用率。
6. 峰值内存。
7. 调度器开销。
8. 失败率。
9. 长任务等待时间。

使用配对 Bootstrap 计算 95% CI。

## 7.5 放行标准

建议满足：

A. 相对最强强基线，完整批次 Makespan 至少下降 5%，且 95% CI 支持正向收益。

或：

B. 合理唯一 CIF/min 提高至少 5%，且 95% CI 支持正向收益。

同时要求：

- CIF 正确性通过。
- 失败率不恶化。
- 长任务不被持续饥饿。
- 资源使用公平。
- 调度器开销可接受。
- 至少两个不同工作负载具有正向结果。

如果只有峰值队列下降，但 Makespan 和有效产出没有改善，不允许放行。

## 7.6 P385 输出

- P385_Independent_Workloads.csv
- P385_Paired_Scheduling_Results.csv
- P385_Makespan_Results.csv
- P385_Throughput_Results.csv
- P385_Resource_Results.csv
- P385_Quality_Results.csv
- P385_95CI_Analysis.md
- P385_GO_STOP_Decision.md

---

# 八、P386：最终报告与第二创新点裁决

## 8.1 算法贡献审查

必须明确 S01 与以下方法的区别：

- FIFO。
- SPT。
- LPT。
- Backpressure。
- Work-Stealing。
- Cost-aware Scheduling。
- Heterogeneous Scheduling。
- Multi-stage Workflow Scheduling。

已有工作不能作为自动否决理由。

必须回答：

1. 这些方法解决了什么问题？
2. S01 继承了什么机制？
3. S01 新增了什么？
4. 为什么新增机制适合 P96？
5. 哪些场景下 S01 比现有方法更好？
6. 哪些场景下没有优势？
7. 收益是否来自某一个简单排序规则？
8. 消融能否证明完整算法各模块的作用？

如果只是将 SPT、Backpressure 和资源分配简单组合，定位为 ENGINEERING_ONLY。

如果提出有意义的阶段成本建模、动态资源匹配和执行反馈机制，并在独立工作负载上证明收益，可以进入 ALGORITHM_CONTRIBUTION。

## 8.2 最终裁决

GO：

新增调度机制、独立收益、正确性和泛化均通过。

CONDITIONAL_GO：

有收益，但需要更多独立工作负载或原创性论证。

ENGINEERING_ONLY：

性能有改善，但只是成熟调度方法的工程组合。

STOP：

没有有效收益或新增机制。

DATA_BLOCKED：

缺少独立工作负载。

HARDWARE_BLOCKED：

硬件不满足异构实验要求。

BUDGET_LIMITED：

资源不足。

INCONCLUSIVE：

证据不足。

不得为了论文要求强行认定 S01 为第二创新点。

---

# 九、M01-Gold Anchor 低成本支线

S01 是本轮主线。

M01 不启动训练，不占用 S01 的 GPU 预算。

如果 CPU 资源允许，在独立目录中完成一个小规模机制验证。

## 9.1 研究目标

修复 P376 中 Header 层 Gold Token 概率下降 10.21pp 的问题。

研究：

真实路径监督与其他合法分支边缘监督之间如何平衡。

## 9.2 候选公式

定义：

q_gold(u|s_t)
=
p_T(u|T(s_t,y_{t+1}^{gold}))。

定义：

q_marginal(u|s_t)
=
Σ_v p_T(v|s_t)p_T(u|T(s_t,v))。

研究：

q_anchor
=
(1-α)q_gold+αq_marginal。

建议初始 α：

0.1、0.25、0.5。

必须重新检查：

- Header Gold Mass。
- 其他六类 C2 状态。
- Gold Token Mass。
- TV。
- KL。
- 分布熵。
- Teacher 成本。

不能使用旧的 16 个前缀单独调参。

必须使用新的开发前缀。

## 9.3 研究目标

检查真实路径锚定能否恢复 Gold Token 概率，同时保留分支监督的信息。

不进行模型训练。

不使用独立确认集调参。

如果概率护栏仍失败，停止该版本。

输出：

- M01_GoldAnchor_Formula.md
- M01_GoldAnchor_Results.csv
- M01_GoldAnchor_Cost.csv
- M01_GoldAnchor_GO_STOP.md

该支线不影响 S01 主线。

---

# 十、资源预算

GPU 总预算上限：

10 GPU·h。

建议：

| 阶段 | GPU·h |
|---|---:|
| P381 成本审计 | 0 |
| P382 调度器实现 | 0 |
| P383 真实异步实验 | 3 |
| P384 消融与压力测试 | 2 |
| P385 独立确认 | 5 |
| P386 报告 | 0 |
| M01 CPU 支线 | 0 |
| 合计 | 10 |

预算为上限，不要求用完。

优先 CPU 实验。

如果 P96 当前没有 GPU Worker，不能虚构 CPU/GPU 异构收益。

必须将 GPU 不可用标记为 HARDWARE_BLOCKED，并继续完成 CPU 多阶段异步调度。

不能抢占其他任务。

不能杀死共享进程。

不能将历史回放模拟当成真实异步实验。

---

# 十一、实验目录与最终交付

根目录：

@PROJECT_ROOT@/experiments/P381_P386_workload_aware_heterogeneous_scheduling/

如果目录已经存在，创建新的唯一目录，不覆盖历史成果。

子目录：

P381_workload_cost_model/

P382_scheduler_implementation/

P383_real_async_benchmark/

P384_resource_ablation/

P385_independent_confirmation/

P386_final_report/

M01_GoldAnchor_CPU_Sidecar/

最终交付：

1. P386_README.md
2. P386_P381_Historical_Profile.md
3. P386_Task_Cost_Model.md
4. P386_Stage_Cost_Profile.csv
5. P386_Cost_Prediction_Results.csv
6. P386_Resource_Requirement_Profile.csv
7. P386_S01_Algorithm.md
8. P386_Scheduler_Architecture.md
9. P386_Scheduling_Trace.csv
10. P386_Baseline_Comparison.csv
11. P386_Async_Benchmark_Results.csv
12. P386_Makespan_Comparison.csv
13. P386_Throughput_Comparison.csv
14. P386_Resource_Utilization.csv
15. P386_Ablation_Results.csv
16. P386_Workload_Generalization.csv
17. P386_Starvation_Analysis.md
18. P386_Independent_Confirmation.csv
19. P386_Paired_Effects.csv
20. P386_Compute_Cost_Summary.md
21. P386_Literature_Novelty_Audit.md
22. P386_Claim_Evidence_Matrix.md
23. P386_Second_Contribution_Recommendation.md
24. P386_M01_GoldAnchor_Sidecar.md
25. P386_GO_STOP_Decision.md
26. P386_Next_20_Directions_Registry.csv
27. SHA256SUMS

必须保留：

- 调度器源码。
- 成本预测模型。
- Worker 配置。
- 任务输入。
- 原始执行日志。
- 调度事件日志。
- CPU/GPU Profile。
- CIF。
- 失败记录。
- 统计脚本。
- 环境信息。
- 相关论文。

所有 SHA256 必须核验。

---

# 十二、执行纪律

1. 第一创新点 C2 不变。
2. D4 保持系统模块定位。
3. D01 和有序 FP64 批量差分保持工程优化定位。
4. S01 是待验证候选，不得预先认定成功。
5. 必须使用真实异步执行。
6. 必须与 FIFO 比较。
7. 必须与固定容量 Backpressure 比较。
8. 必须与 SPT 比较。
9. 必须与 LPT 比较。
10. 必须与资源感知贪心比较。
11. 不允许只进行历史耗时回放。
12. 不允许只降低队列峰值就宣称收益。
13. 不允许通过增加 Worker 制造加速。
14. 不允许丢弃慢任务。
15. 不允许牺牲 CIF 正确性。
16. 不允许忽略失败和超时。
17. 不允许让长任务永久饥饿。
18. 不允许把 CPU 结果冒充 GPU 异构结果。
19. 不允许将调度工程集成直接包装为原创算法。
20. 不允许使用测试工作负载调整调度参数。
21. 未执行实验不得标记 STOP。
22. 资源不足标记 BUDGET_LIMITED 或 HARDWARE_BLOCKED。
23. M01 不启动训练。
24. 一个方向失败后，仍应完成其他可独立执行的实验。
25. 不为了论文要求强行确定第二创新点。

---

# 十三、立即执行顺序

第一步：

读取 P375 的 S01 历史实现和 P167–P173、P312 的相关实验。

第二步：

完成 P381，建立不同晶体重建任务的分阶段成本模型。

第三步：

完成 P382，开发动态工作量感知异构调度器。

第四步：

完成 P383，与 FIFO、固定 Backpressure、SPT、LPT 和资源感知贪心进行真实异步比较。

第五步：

完成 P384，进行调度算法消融、资源压力测试和长任务公平性测试。

第六步：

如果 P383/P384 有明确收益，完成 P385 独立确认。

第七步：

完成 P386，给出第二创新点资格裁决。

第八步：

在不占用主线资源的情况下，可以完成 M01-Gold Anchor 的 CPU 小规模概率验证。

最终必须回答：

- 结构特征能否可靠预测 P96 各阶段计算成本？
- 历史耗时排序是否足以解释调度收益？
- 阶段成本预测是否提供独立增量？
- 动态资源匹配是否优于简单 SPT？
- 动态 Backpressure 是否真正改善 Makespan？
- 是否能够提高合理唯一 CIF/min？
- 是否能够在长短任务混合时避免资源浪费？
- S01 是否具有独立的调度算法贡献？
- 是否值得作为计算机专业硕士论文第二创新点？

**最终目标：在 C2 保持第一创新点的条件下，研究一种面向晶体重建多阶段计算特征的工作量感知异构调度算法，在相同资源预算和任务集合下，提高完整 P96 的有效重建吞吐，并通过真实异步执行和独立工作负载证明其收益。**