# P358–P362：NequIP 等变模型计算与力推理优化专项研究

## 一、项目总体目标

项目根目录：

@PROJECT_ROOT@/

研究主题：

Efficient Equivariant Computing and Force Inference for Crystal Reconstruction。

中文：

面向晶体结构重建的高效等变计算与力推理优化方法研究。

基础系统：

MatterGPT + SLICES + C2 + P96 + D4。

本轮研究目标：

围绕 P96 中 NequIP 精修阶段，寻找 20 个具有独立算法贡献的计算机研究方向，逐项完成查新、源码审计、最小实现、真实性能测试和强基线对照。

最终判断是否存在能够成为论文第二创新点的方法。

研究范围：

- E(3)/O(3) 等变神经网络。
- Irrep Tensor Product。
- Clebsch-Gordan 系数计算。
- 等变消息传递。
- Energy/Force 自动微分。
- CUDA Kernel。
- Triton。
- GPU 编译器。
- 自动微分。
- 数值优化。
- 等变模型压缩。
- 力推理加速。
- 数值误差控制。
- 科学计算与 AI Infra。

不能为了使用某项技术而创造不存在的问题。

必须从实际 NequIP Checkpoint、源码、计算图和 Profiling 出发。

---

# 二、论文贡献与历史成果冻结

## 2.1 第一创新点

C2：基于动态周期拓扑状态的 SLICES 自回归约束解码算法。

永久保留。

不得修改或替换。

## 2.2 系统模块

D4：质量过滤与 MaxMin 候选选择。

继续保留。

## 2.3 已有工程优化

D01：保序根路径共享。

有序 FP64 批量差分。

两者保留为工程优化，不得重复计算其已有收益。

## 2.4 P353–P357 的关键证据

历史 P96 时间分布：

| 阶段 | 耗时占比 |
|---|---:|
| L-BFGS-B | 43.9% |
| GFN-FF 目标构建 | 38.5% |
| NequIP 精修 | 12.8% |
| 其他 | 4.8% |

NequIP ASE 调用内部：

| 计算阶段 | 占比 |
|---|---:|
| 联合模型计算 | 88.98% |
| 周期邻居图构建 | 3.86% |
| 其他 | 7.16% |

统计来自 90 个真实状态的同次 ASE 调用。

基于历史耗时比例，NequIP 联合模型计算约占完整 P96 的：

12.8% × 88.98% ≈ 11.39%。

这只是历史成本上限估算，不代表当前所有结构具有相同占比。

本轮必须重新测量。

如果完全消除 NequIP 模型计算，理论上完整 P96 的最大改善也只有约 11.39%。

因此必须同时研究：

1. 如何降低单次模型计算成本。
2. 如何在质量护栏下减少昂贵模型求值次数。

不能只优化局部 Tensor Product Kernel。

## 2.5 P353–P357 已探索的方向

读取完整报告：

@PROJECT_ROOT@/experiments/P353_P357_gfnff_nequip_optimization/

必须逐项读取：

- P357_README.md。
- P357_20_Directions_Results.md。
- P357_20_Directions_Comparison.csv。
- P357_GO_STOP_Decision.md。
- NequIP 源码审计。
- NequIP Profiling。
- 邻居图分析。
- CPU/GPU Profile。
- 全部失败和工程探索记录。

已知：

- GFN-FF 目标构建占完整 P96 的 35.39%。
- 其中 93.59% 来自原生初始化。
- NequIP 邻居图构建仅占 ASE 调用 3.86%。
- NequIP 联合模型计算占 88.98%。

因此：

不得重新把普通邻居列表构建、普通邻居缓存、普通 Batch、Edge Sorting 或 CPU/GPU 自适应包装为新创新点。

## 2.6 历史方法去重

必须检查 P0–P357。

特别排除：

- 普通 Neighbor List 优化。
- 普通 Graph Batching。
- 普通 Edge Sorting。
- 普通 Energy/Force 联合调用。
- 普通 Feature Graph 优化。
- 普通 CPU/GPU 自适应。
- 普通局部增量 NequIP 计算。
- 普通 Work-Stealing。
- 普通 Backpressure。
- 普通混合精度。
- 普通数值差分。
- 普通计算依赖缓存。

如果新方向与历史方法存在重叠，必须说明新的数学机制、数据结构或执行模型。

---

# 三、P358：NequIP 源码、计算图与硬件 Profiling

本阶段不预设具体算法。

先完整理解 NequIP。

## 3.1 模型身份审计

核查：

- NequIP 具体版本。
- Checkpoint。
- 网络配置。
- Irrep 配置。
- Layer 数量。
- 每层通道数量。
- Spherical Harmonics 阶数。
- Radial Basis。
- Tensor Product 配置。
- Cutoff。
- Neighbor List 设置。
- Energy/Force 接口。
- 推理精度。
- 训练精度（如果可查）。

不能根据 NequIP 的通用论文推测当前模型的真实架构。

必须读取当前 Checkpoint 对应配置和源码。

如果当前模型实际上采用了其他架构或经过修改，按照实际模型进行研究。

## 3.2 完整计算图审计

从 ASE Calculator 入口追踪：

1. 输入结构。
2. 坐标和晶胞转换。
3. 周期图输入。
4. Edge Feature。
5. Radial Basis。
6. Spherical Harmonics。
7. Irrep Tensor Product。
8. Message Passing。
9. Scatter Aggregation。
10. Readout。
11. Energy。
12. Force。
13. 自动微分。
14. 后处理。

实际不存在的计算阶段不得伪造。

建立计算图：

G=(V,E)。

每个节点记录：

- 输入 Shape。
- 输出 Shape。
- Dtype。
- Irrep 类型。
- 张量维度。
- 调用次数。
- 单次耗时。
- 内存占用。
- 是否参与梯度。
- 是否可以编译。
- 是否存在数据复制。

## 3.3 算子级 Profiling

对实际热点分别测量：

- Spherical Harmonics。
- Radial Basis。
- Tensor Product。
- CG Contraction。
- Message Passing。
- Scatter/Reduce。
- Linear Projection。
- Energy Readout。
- Force Gradient。
- 其他实际存在的算子。

使用：

- PyTorch Profiler。
- Nsight Systems。
- Nsight Compute。
- CUDA Event。
- torch.profiler。
- 适用的 Triton Profiler。

必须区分：

模型前向时间。

Force 反向求导时间。

内存分配时间。

Kernel Launch 时间。

CPU/GPU 同步时间。

不能将整个 ASE 调用都归为 Tensor Product 时间。

## 3.4 Tensor Product 分析

如果当前模型使用 e3nn 或相关 Tensor Product 实现，重点检查：

- Irrep 输入与输出。
- CG 系数。
- Tensor Product Path。
- 每条路径的维度。
- 路径数量。
- 权重数量。
- 中间张量规模。
- 计算量。
- 显存读写。

建立每层 Tensor Product 的成本表。

特别分析：

哪些路径计算量最大？

哪些路径产生较大的中间张量？

哪些路径在不同层之间重复出现相似结构？

哪些路径理论上可以合并或重新排列？

不能仅依据张量维度推断实际计算耗时。

## 3.5 Force 计算审计

确认 NequIP 当前如何计算力：

\[
F_i=-\frac{\partial E}{\partial r_i}
\]

核查：

- Energy 是否只计算一次。
- Force 是否通过 Autograd。
- 是否使用 create_graph。
- 是否启用高阶梯度。
- 是否重复执行 Forward。
- 是否保存大量 Activation。
- 是否存在重复 Autograd Graph。
- 是否存在不必要的 Retain Graph。
- 是否存在多余的坐标和张量复制。

重点区分：

一次 Energy Forward。

一次 Force Backward。

优化器触发的多次模型调用。

不同结构之间的独立调用。

## 3.6 GPU Profiling

检查：

- GPU 架构。
- Compute Capability。
- CUDA。
- PyTorch。
- e3nn。
- Triton。
- cuEquivariance（如果适用）。
- GPU 显存。
- SM 数量。
- Tensor Core 支持。
- Shared Memory。
- Register 使用。

如果 GPU 不支持某些特性，不得伪造硬件实验。

正式性能测试必须尽量在独占 GPU 上完成。

不得杀死共享进程。

## 3.7 结构分层

至少选择 60 个历史认证结构。

分组：

- 小原子数。
- 中等原子数。
- 大原子数。
- 不同周期秩。
- 不同邻居数量。
- 不同 Edge 数量。
- 不同晶胞规模。
- 不同精修收敛状态。

保留：

- 快速成功。
- 慢速成功。
- 失败。
- 超时。

不得只选择容易处理的结构。

## 3.8 P358 输出

- P358_NequIP_Model_Audit.md
- P358_Model_Config.yaml
- P358_Computation_Graph.md
- P358_Irrep_Configuration.csv
- P358_Tensor_Product_Profile.csv
- P358_Force_Autograd_Profile.csv
- P358_GPU_Profile.md
- P358_Shape_Statistics.csv
- P358_Stage_Timing.csv
- P358_Bottleneck_Analysis.md
- P358_GO_STOP_Decision.md

---

# 四、P359：建立 20 个独立算法方向

必须根据 P358 的真实 Profiling 结果决定是否保留以下候选。

以下 20 项是研究池，不是预先确认的创新点。

如果某项与当前架构不匹配、历史已探索或不存在对应瓶颈，必须替换为新的、具有实际依据的方向。

## 第一组：等变张量计算算法（K01–K06）

### K01：Irrep Tensor Product 收缩顺序优化

研究：

同一个等变张量计算图是否存在不同的合法收缩顺序？

不同收缩顺序可能产生不同的中间张量规模和计算成本。

研究：

- Contraction Ordering。
- 中间张量维度预测。
- Register Pressure。
- Memory Traffic。
- 计算量估计。

强基线：

- 当前 e3nn 实现。
- 当前 NequIP 默认 Tensor Product。
- 适用的 cuEquivariance 实现。
- 小规模 Exhaustive Contraction Oracle。

主要收益：

减少 Tensor Product 计算时间和中间内存。

必须保持等变性和数值正确性。

### K02：Irrep 选择规则驱动的精确路径剪枝

研究：

利用角动量三角条件、Parity 和 Irrep 组合规则，识别真正不可能产生有效输出的路径。

必须检查当前 e3nn 编译阶段是否已经完成这些剪枝。

不能重复已有的标准选择规则。

新增算法必须进一步证明能够减少当前实现中仍然执行的冗余计算。

### K03：Block-Sparse Irrep Tensor Product

研究：

不同 Irrep Block 之间是否存在可利用的块稀疏结构。

建立：

- Irrep Block 索引。
- Block Sparse Tensor Product。
- 稀疏权重布局。
- 稀疏计算调度。

强基线：

- Dense Tensor Product。
- 现有 e3nn 实现。
- 适用的 cuEquivariance。

必须证明稀疏索引和 Gather 成本不会抵消收益。

### K04：Clebsch-Gordan 系数压缩与生成

研究：

CG 系数的存储、加载和计算是否构成真实瓶颈。

候选：

- 对称性压缩。
- 稀疏系数表示。
- 结构化索引。
- 系数按需生成。
- 缓存友好布局。

必须与当前实现的预计算策略比较。

不能仅减少文件大小就宣称性能提升。

### K05：Radial-Equivariant 联合计算

研究：

Radial Basis 和 Spherical Harmonics/Tensor Product 之间是否存在可联合计算的部分。

重点：

- 径向权重。
- 角向特征。
- Tensor Product Path。
- 中间张量。
- 数据搬运。

如果当前实现已经融合，必须停止重复研究。

### K06：Tensor Product 与 Message Aggregation 融合

研究：

能否在保持等变计算正确性的前提下，将 Tensor Product 和后续消息聚合联合执行。

目标：

- 减少中间 Tensor。
- 减少 Global Memory 访问。
- 减少 Kernel Launch。
- 降低显存峰值。

必须与普通 Tensor Product Kernel 和现有融合实现比较。

---

## 第二组：等变 GPU Kernel 与编译优化（K07–K10）

### K07：Irrep-aware Scatter-Reduce Kernel

研究：

NequIP 的消息聚合是否存在特殊的 Irrep 通道结构，可以据此设计更高效的 Scatter/Reduce Kernel。

重点：

- Irrep Channel Layout。
- Reduction 顺序。
- 内存访问。
- Atomic 冲突。
- Warp Mapping。

不得重复普通 Edge Sorting 或邻居图构建优化。

### K08：Irrep 感知 Warp 映射

研究：

不同 Irrep 的维度和计算量不同，统一 Warp 映射可能存在资源浪费。

研究：

- Warp-to-Irrep Mapping。
- CTA 切分。
- Tile。
- Register Pressure。
- Shared Memory。
- 不同路径的并行粒度。

必须与当前 GPU Kernel 和 CUTLASS/Triton 适用实现比较。

### K09：等变中间张量生命周期优化

研究：

Tensor Product 和消息传递中的中间张量何时真正需要保留。

研究：

- Buffer Reuse。
- Register Residency。
- Shared Memory。
- Tensor 生命周期。
- 中间结果延迟物化。
- 安全释放。

必须与 PyTorch 当前内存管理及编译器优化比较。

不能把普通内存复用包装为新算法。

### K10：Irrep 路径成本感知执行计划

研究：

根据 Irrep 组合、通道维度、Edge 数量和硬件资源，动态选择不同执行 Kernel。

输入：

- Irrep 配置。
- Path 数量。
- Tensor Shape。
- Dtype。
- GPU 资源。

输出：

- Kernel Variant。
- Tile。
- Warp 数量。
- Contraction Plan。

必须和静态规则及现有 Autotuning 比较。

---

## 第三组：Force 与数值优化算法（K11–K15）

### K11：NequIP Force 的自定义 VJP

研究：

NequIP Force 需要计算能量对坐标的梯度。

检查现有 Autograd 图中是否存在：

- 不必要的中间 Tensor。
- 重复的梯度计算。
- 不必要的保存与复制。
- 可通过自定义 VJP 优化的算子。

研究自定义反向计算。

必须保证：

\[
F=-\nabla_r E
\]

与原始模型的力结果一致。

不能重复 P352 的 Stage 2 自定义求导实验。

### K12：Force 计算的 AD 模式选择

研究：

不同模型结构、原子数量和输出形式下，自动微分模式是否影响计算效率。

比较适用的：

- Reverse Mode。
- Forward Mode。
- VJP。
- JVP。
- Vectorized Jacobian。
- 自定义导数。

必须分析理论复杂度和实际计算图。

不能因为某种 AD 模式名字更新就认定其更快。

### K13：Matrix-free Hessian-Vector Product

研究：

NequIP Force 对坐标的变化可以通过 Hessian-Vector Product 研究局部曲率。

研究：

\[
H(x)v=\nabla^2 E(x)v
\]

利用 Matrix-free 方法减少显式 Hessian 存储。

可能用于：

- 曲率分析。
- 几何优化。
- 收敛诊断。
- 自适应步长。

必须比较 HVP 额外计算成本与优化迭代减少量。

不能只报告单次 HVP 的计算时间。

### K14：曲率感知的 NequIP 几何优化器

研究：

在 NequIP 力评估昂贵的情况下，能否利用曲率信息减少完整 Force Evaluation 次数。

候选：

- Newton-CG。
- Trust Region。
- L-BFGS。
- HVP-assisted Optimization。
- 自适应 Line Search。

必须保持相同的几何目标和收敛条件。

对照当前 P96 精修优化器。

如果只是更换成熟优化器且没有独立算法机制，定位 ENGINEERING_ONLY。

### K15：NequIP 等变张量计算的误差控制混合精度

研究：

不同 Tensor Product Path 的数值敏感性可能不同。

根据：

- Irrep 阶数。
- CG 系数。
- 中间张量尺度。
- Force 敏感性。
- 误差传播。

选择不同计算精度。

候选：

- FP64。
- FP32。
- TF32。
- BF16。
- FP16。

必须严格检查等变性、力误差和最终几何质量。

不能简单把所有计算切换为 FP16。

---

## 第四组：模型压缩与自适应计算（K16–K20）

### K16：带误差证书的低秩 Tensor Product

研究：

Tensor Product 权重是否存在低秩结构。

候选：

- Low-rank Factorization。
- Tucker。
- Tensor Train。
- Structured Factorization。

必须研究：

- 权重重建误差。
- Force 误差。
- 能量误差。
- 等变性保持。
- 推理速度。

不能只比较参数量。

### K17：力误差控制的动态 Tensor Product Path Pruning

研究：

不同 Tensor Product Path 对最终力的贡献可能不同。

研究动态选择需要执行的路径。

必须有：

- 路径贡献估计。
- 力误差估计。
- 保守误差上界。
- 高精度回退。

对照：

- 全路径计算。
- 静态路径剪枝。
- 普通低秩近似。
- 新的误差控制动态路径选择。

### K18：轻量级等变 NequIP 蒸馏

研究：

能否将冻结 NequIP Teacher 蒸馏为计算成本更低的等变 Student。

训练目标可以包括：

- Energy。
- Force。
- Virial/Stress（仅在实际需要时）。
- 中间特征。
- 等变一致性。

必须检查是否已有直接的 NequIP 压缩方法。

不能把普通 Knowledge Distillation 直接认定为原创。

主要评价：

- 模型前向时间。
- Force 计算时间。
- 参数量。
- 显存。
- 最终 CIF 质量。
- 几何非劣效。

如果需要训练，独立保存数据划分和训练 Seed。

### K19：力敏感度驱动的自适应计算深度

研究：

不同结构是否需要相同数量的等变消息传递计算？

根据：

- 中间特征。
- 力变化。
- 不确定性。
- 层间输出一致性。

研究安全的提前停止或动态计算深度。

必须防止提前退出造成力误差。

对照：

- 原始完整 NequIP。
- 固定层数模型。
- 普通 Early Exit。
- 新的力敏感度控制。

如果没有可信的误差判据，不得放行。

### K20：Trust-Region NequIP 力代理

研究：

几何优化过程中可能存在大量相近坐标的模型求值。

不采用普通缓存或直接复用旧 Feature。

研究在局部信赖域内建立 NequIP 力的低阶近似模型。

每次近似预测必须有：

- Trust Region。
- 误差估计。
- 精确模型校验。
- 失效规则。
- 回退机制。

对照：

- 每步完整 NequIP。
- 普通精确缓存。
- 简单 Taylor Approximation。
- 新的误差控制代理模型。

主要指标：

- NequIP 完整调用次数。
- 代理调用次数。
- 力误差。
- 几何收敛率。
- 完整 P96 时间。

必须证明相对普通优化器和精确调用策略有独立收益。

---

# 五、P359：20 个方向查新与历史去重

必须逐项核查：

- NequIP 原始论文。
- e3nn。
- Allegro。
- MACE。
- cuEquivariance。
- Equiformer。
- Tensor Product Optimization。
- Equivariant GPU Kernels。
- AOTAutograd。
- torch.compile。
- Triton。
- CUTLASS。
- 适用的 NequIP 蒸馏与压缩研究。
- 适用的科学机器学习优化器研究。

根据方向选择最相关的工作。

每个方向至少查阅三项直接相关工作。

必须查阅原始论文和实际开源实现。

特别检查 NVIDIA cuEquivariance 和 e3nn 的最新实现。

不能把已有的等变 Tensor Product 优化简单改名为新方法。

## 5.1 历史去重

重点排除：

- P357 普通 Neighbor List 优化。
- P357 普通 Graph Batching。
- P357 Edge Sorting。
- P357 Energy/Force 联合计算。
- P357 通用 Feature Graph 优化。
- P357 CPU/GPU 自适应。
- P357 局部增量 NequIP 计算。
- P313 GPU 约束 Kernel。
- P261–P267 通用 GPU Autotuning。
- P352 Stage 2 数值差分。
- 普通 Mixed Precision。
- 普通模型蒸馏。
- 普通 Early Exit。

如果某方向已有直接先例，必须明确其新增算法机制。

没有独立机制的方向标记 STOP 或 ENGINEERING_ONLY。

## 5.2 P359 输出

- P359_20_Directions_Registry.csv
- P359_Literature_Audit.md
- P359_Related_Work_Comparison.csv
- P359_Algorithm_Definitions.md
- P359_Historical_Deduplication.md
- P359_Feasibility_Analysis.csv
- P359_GO_STOP_Decision.md

---

# 六、P360：20 项最小实现与真实 Pilot

20 个方向都必须完成最小探索。

不能只做 Top 5。

但不适用的方向允许在源码审计后标记 NOT_APPLICABLE，必须给出证据，并用新的独立候选替换。

## 6.1 统一基线

B0：原始 NequIP。

B1：现有 e3nn 实现。

B2：适用的 cuEquivariance 实现。

B3：适用的 Torch Compile/AOTAutograd。

B4：适用的优化 Kernel 或数值算法。

B5：新方法。

不要求所有方向都使用全部基线，必须根据实际算法类型选择最强可复现对照。

## 6.2 正确性护栏

所有新实现必须保持：

- Energy。
- Force。
- 周期边界。
- 原子排列等变性。
- 旋转等变性。
- 平移不变性。
- 晶胞处理。
- 最终几何结果。

特别检查：

E(3)/O(3) 对称性。

旋转后力应按照相应旋转矩阵变换。

原子置换后输出必须保持一致的置换关系。

对于近似方法，必须提供误差控制或严格非劣效实验。

## 6.3 模型一致性

冻结原始 NequIP Teacher。

不允许为了让新算法通过而偷偷修改 Teacher 权重。

需要训练 Student 时，独立保存：

- 数据。
- Checkpoint。
- Seed。
- 超参数。
- 训练日志。
- 验证集。
- 独立测试集。

## 6.4 Pilot 指标

模型层：

- Forward Latency。
- Force Backward Latency。
- Energy Error。
- Force MAE。
- Force Max Error。
- Equivariance Error。
- Peak Memory。
- GPU Utilization。
- Kernel Count。

P96 层：

- NequIP 总耗时。
- 完整 P96 总耗时。
- 收敛率。
- CIF 合理率。
- 最大力。
- 几何误差。
- 每个成功 CIF 的平均成本。

## 6.5 20 项最低要求

每项至少：

1. 明确算法定义。
2. 源码实现或参考实现。
3. 正确性测试。
4. 一个真实代表性工作负载。
5. 与适用强基线比较。
6. 记录性能与资源成本。
7. 失败分析。
8. GO/STOP 裁决。

未执行的实验不得标记 STOP。

## 6.6 P360 输出

每个方向保存：

- Algorithm.md
- Implementation.md
- Correctness.csv
- Performance.csv
- Force_Accuracy.csv
- Equivariance_Test.csv
- Memory_Profile.csv
- Failure_Analysis.md
- Compute_Cost.md
- GO_STOP_Decision.md
- SHA256SUMS

---

# 七、P361：最多三个候选进入完整 P96 对照

从 20 项中筛选最多三个具有明确正向证据和独立算法机制的候选。

必须至少保留：

B0：原始 P96。

B1：D01。

B2：D01 + 有序 FP64 批量差分。

B3：新 NequIP 优化方法。

B4：新方法 + 现有工程优化（只有在存在明确组合依据时）。

所有方法使用相同：

- 初始结构。
- 初始晶胞。
- 原子坐标。
- NequIP Checkpoint（Student 蒸馏方案除外，单独标注）。
- 推理精度协议。
- 力计算接口。
- 收敛条件。
- 优化器设置。
- 软件版本。
- 硬件。

## 7.1 主要终点

完整 P96 重建时间。

辅助终点：

- NequIP Forward 次数。
- Force Backward 次数。
- 单次模型计算时间。
- 总模型计算时间。
- 峰值显存。
- GPU Utilization。
- Energy Error。
- Force Error。
- 几何误差。
- CIF 合理率。
- 成功率。
- P50/P95。

## 7.2 端到端收益门槛

由于历史 NequIP 模型计算只占完整 P96 的约 11.39%，必须考虑 Amdahl 上限。

建议：

- 完整 P96 加速至少 3%，且配对 95% CI 支持正向收益；或
- NequIP 计算成本降低至少 25%，完整 P96 有明确正向收益，几何和力质量通过。

对于蒸馏或近似方法：

必须同时通过独立结构的质量非劣效。

不能用较低模型误差代替最终 CIF 质量评价。

不能只展示单个 Kernel 的加速。

## 7.3 P361 输出

- P361_Top3_Selection.md
- P361_Full_P96_Results.csv
- P361_Force_Accuracy.csv
- P361_Equivariance_Results.csv
- P361_Geometry_Quality.csv
- P361_Paired_Effects.csv
- P361_Compute_Cost.csv
- P361_GO_STOP_Decision.md

---

# 八、P362：独立确认与第二创新点最终裁决

## 8.1 独立测试

使用未参与算法设计、参数调整和模型选择的独立结构。

建议至少 64 个独立结构。

如果独立数据不足：

进行功效分析并标记 INCONCLUSIVE。

必须包含：

- 不同原子数。
- 不同周期秩。
- 不同图规模。
- 快速成功结构。
- 慢速成功结构。
- 失败结构。

不得只选择容易处理的结构。

P146 Final 的 160 个封存组成保持封存。

P352 和其他历史确认集必须先核对身份与使用记录，不能默认可以重复使用。

## 8.2 统计要求

采用结构级配对 Bootstrap 计算 95% CI。

如果涉及蒸馏训练：

至少使用三个独立训练 Seed。

如果是确定性 Kernel 优化：

使用多个独立结构、多个 Shape 和重复性能测量。

不能把同一结构的多个 Force Evaluation 当作独立统计样本。

## 8.3 最终裁决

GO：

- 独立算法机制。
- 超过强基线。
- 完整 P96 实际收益。
- 力与几何质量通过。
- 独立结构确认通过。

CONDITIONAL_GO：

有正向收益，但原创性或独立确认仍有缺口。

ENGINEERING_ONLY：

性能改善来自成熟实现或工程优化。

STOP：

无独立算法增量或没有实际收益。

DATA_BLOCKED：

数据不足。

HARDWARE_BLOCKED：

缺少对应 GPU。

IMPLEMENTATION_BLOCKED：

实现或正确性失败。

BUDGET_LIMITED：

资源不足。

INCONCLUSIVE：

证据不足。

如果全部失败：

SECOND_CONTRIBUTION_NOT_FOUND。

不能为了论文要求强行确定第二创新点。

---

# 九、资源预算

GPU 总预算上限：

10 GPU·h。

建议分配：

| 阶段 | GPU·h |
|---|---:|
| P358 Profiling | 1 |
| P359 查新和算法定义 | 0 |
| P360 20 项 Pilot | 4 |
| P361 Top 3 完整 P96 | 2 |
| P362 独立确认 | 3 |
| 合计 | 10 |

预算是上限，不要求全部消耗。

如果没有独占 GPU：

继续 CPU 源码审计、算法分析和参考实现。

不得抢占其他共享任务。

不得杀死已有进程。

GPU 正式性能测试必须尽量保证独占。

不能把 CPU 测试冒充 GPU 测试。

## 9.1 特别要求

如果 P96 的 NequIP 阶段仍只占约 12.8%，不要盲目投入大量 GPU 资源。

先判断减少模型计算是否能够转化为完整 P96 收益。

如果任何局部 Kernel 的理论端到端收益上限不足 1%，除非具有明显的模型压缩或计算调用次数减少机制，否则不应进入大规模实验。

---

# 十、实验目录与最终交付

根目录：

@PROJECT_ROOT@/experiments/P358_P362_nequip_equivariant_compute_optimization/

如果已经存在，创建新的唯一目录，不覆盖历史文件。

子目录：

P358_nequip_source_and_runtime_audit/

P359_twenty_algorithm_directions/

P360_twenty_direction_pilots/

P361_full_p96_confirmation/

P362_independent_confirmation/

最终交付：

1. P362_README.md
2. P362_NequIP_Model_Audit.md
3. P362_Computation_Graph.md
4. P362_Irrep_Configuration.csv
5. P362_Tensor_Product_Profile.csv
6. P362_Force_Autograd_Profile.csv
7. P362_GPU_Profile.md
8. P362_20_Directions_Registry.csv
9. P362_20_Directions_Comparison.csv
10. P362_20_Directions_Results.md
11. P362_Literature_Novelty_Audit.md
12. P362_Algorithm_Definitions.md
13. P362_Correctness_Results.csv
14. P362_Force_Accuracy.csv
15. P362_Equivariance_Results.csv
16. P362_GPU_Performance.csv
17. P362_Full_P96_Runtime.csv
18. P362_Geometry_Quality.csv
19. P362_Paired_Effects.csv
20. P362_Independent_Confirmation.csv
21. P362_Compute_Cost_Summary.md
22. P362_Claim_Evidence_Matrix.md
23. P362_Top5_Ranking.md
24. P362_Second_Contribution_Ranking.md
25. P362_Thesis_Recommendation.md
26. P362_GO_STOP_Decision.md
27. P362_Next_20_Directions_Registry.csv
28. SHA256SUMS

所有源码、配置、Checkpoints、日志、原始数据、Profiling、失败案例和统计脚本必须归档。

所有 SHA256 必须核验。

不得伪造结果、文件路径和性能数据。

---

# 十一、执行纪律

1. C2 永远作为第一创新点。
2. D4 保留为系统模块。
3. D01 和有序 FP64 批量差分保留为工程优化。
4. 不重复 P353–P357 已完成的 20 项方向。
5. 不重复普通邻居图构建。
6. 不重复普通 Graph Batching。
7. 不重复普通 Edge Sorting。
8. 不重复普通 CPU/GPU 自适应。
9. 不重复普通 Energy/Force 联合调用。
10. 不重复普通 Feature Graph 优化。
11. 不把普通 Tensor Product 实现包装为原创。
12. 不把成熟 cuEquivariance 调用包装为原创。
13. 不通过改变 NequIP 权重制造虚假的推理加速。
14. 不牺牲等变性。
15. 不牺牲力计算正确性。
16. 不放宽几何质量护栏。
17. 不把局部 Kernel 加速当作完整 P96 收益。
18. 不把模型推理加速等同于 CIF 重建加速。
19. 不将未执行实验标记 STOP。
20. 不因某个方向失败而结束其余方向。
21. 不强行融合不相关方法。
22. 所有方向失败后允许下一轮寻找全新 20 个方向。

---

# 十二、立即执行顺序

第一步：

读取 P357 完整源码、NequIP Checkpoint 配置和实际计算图。

第二步：

完成 P358，确定 Tensor Product、Force Autograd 和模型推理的真实成本。

第三步：

完成 P359，提出并查新 20 个独立算法方向。

第四步：

完成 P360，逐项完成最小 Pilot。

第五步：

选择最多三个方向进入 P361。

第六步：

完成完整 P96 公平对照。

第七步：

使用独立结构开展 P362 确认。

第八步：

生成完整研究报告。

最终必须明确回答：

- NequIP 的主要模型计算到底发生在哪些算子？
- Tensor Product 是否存在可优化的计算路径？
- Force Autograd 是否存在重复或不必要的计算？
- 能否减少模型计算次数而不破坏几何质量？
- 哪些收益只是 Kernel-level，哪些能转化为完整 P96 加速？
- 是否找到了具备独立算法贡献的第二创新点？

**最终目标：保持 C2 为第一创新点，围绕 NequIP 等变模型的真实计算瓶颈，找到一项具有独立算法机制、超过最强基线、保持能量和力计算正确性，并能够改善完整晶体重建效率的第二创新点。**

如果本轮全部失败，必须如实给出 SECOND_CONTRIBUTION_NOT_FOUND，并为下一批全新研究建立去重登记表。