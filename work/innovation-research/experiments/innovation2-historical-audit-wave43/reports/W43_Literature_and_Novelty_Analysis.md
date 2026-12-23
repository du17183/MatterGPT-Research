# W43 · 数值优化文献与新颖性分析

依据原论文、官方文档和版本化源码定位已有方法。文献中的速度、精度与收敛结果各自有工作负载，W43 没有把其数字用作 B3 对照实测。

| 技术方向 | 论文、开源实现与成熟库 | B3 的具体边界 |
|---|---|---|
| 并行数值微分 | Voglis 等 DERLIB 有串行、OpenMP 和 MPI 版本，利用有限差分探针独立性。SciPy 1.16 起为若干优化器加入 workers。L-BFGS-B 接收 map 型接口并行评估差分。[DERLIB 原论文和程序说明](https://doi.org/10.1016/j.cpc.2009.02.004) · [SciPy 1.16 发布说明](https://docs.scipy.org/doc/scipy-1.16.0/release/1.16.0-notes.html) · [版本化源码](https://github.com/scipy/scipy/blob/v1.16.0/scipy/optimize/_numdiff.py) | 探针独立、按索引返回是通用技术。B3 针对 SLICES 目标批化几何物化，同时维持指定的标量计算链。缺 SciPy workers 同资源实测。 |
| 批量有限差分 | Gill 等分析优化中的前向差分间隔。SciPy 向量数值微分及 JuliaDiff 提供向量化、预分配或稀疏微分。NumPy 在部分归约维度可用成对求和。[前向差分论文](https://doi.org/10.1137/0904025) · [SciPy jacobian](https://docs.scipy.org/doc/scipy/reference/generated/scipy.differentiate.jacobian.html) · [FiniteDiff.jl](https://github.com/JuliaDiff/FiniteDiff.jl) · [NumPy sum](https://numpy.org/doc/stable/reference/generated/numpy.sum.html) | 扰动堆叠、可表示分母和向量化已有先例。B3 保持边界、图几何和排斥项语义。本地 NumPy 对照已经用顺序累加，差异仍可先从逐项幂出现。 |
| 确定性并行优化 | L-BFGS-B 原法定义有界有限内存求解。可复现 PCG 研究展示中间数值一致性对全迭代的重要性，提供 MPI 实现。oneMKL 在约束环境提供条件数值可重复性。[L-BFGS-B](https://doi.org/10.1137/0916069) · [并行 PCG](https://arxiv.org/abs/2005.07282) · [ReproCG](https://github.com/riakymch/ReproCG) · [oneMKL](https://www.intel.com/content/www/us/en/docs/onemkl/developer-reference-dpcpp/2024-1/numerical-reproducibility.html) | 在固定驱动、BLAS、边界和停止规则下，B3 验证了目标、梯度与接受点。结论适用于受测环境和工作负载。 |
| 可复现浮点计算 | Higham 研究求和顺序与误差。Ahrens/Demmel/Nguyen 的 ReproBLAS 以有界状态累加实现更强的次序无关可重复目标。[Higham](https://doi.org/10.1137/0914050) · [ReproBLAS 技术报告](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2016/EECS-2016-121.html) · [实现](https://github.com/willow-ahrens/ReproBLAS) | B3 复制串行参考的特定左折叠和标量项，采用更准确或次序无关的求和也可能改变参考结果。任意硬件、编译器或浮点顺序下的结论未经验证。 |
| 预算受限数值优化 | Moré/Wild 用目标求值次数构造 DFO 性能分布。PRIMA/PDFO 与 NLopt 提供评价预算接口。SciPy 文档指明数值差分可超原生 maxfun。[Moré/Wild](https://doi.org/10.1137/080724083) · [PDFO](https://doi.org/10.1007/s12532-024-00257-9) · [PRIMA](https://github.com/libprima/prima) · [NLopt](https://nlopt.readthedocs.io/en/stable/NLopt_Reference/) · [SciPy L-BFGS-B](https://docs.scipy.org/doc/scipy-1.16.0/reference/optimize.minimize-lbfgsb.html) | B3 的具体增量是用真实完整 FG 作原子预留单元，控制物理求值、缓存、失败结算和可返回状态，在同一反例核验串行与批处理。没有证据表明预算模块在常规持出本身加速。 |
| 神经网络辅助数值求解 | Andrychowicz 等学习优化器，Hausner 等用 GNN 学习稀疏分解预条件器。PETSc KSP 提供成熟 Krylov/预条件器参照。[学习优化器](https://proceedings.neurips.cc/paper_files/paper/2016/hash/fb87582825f9d28a8d42c5e5e5e8b23d-Abstract.html) · [学习不完全分解](https://arxiv.org/abs/2305.16368) · [作者代码](https://github.com/paulhausner/neural-incomplete-factorization) · [PETSc KSP](https://petsc.org/release/manual/ksp/) | 必须以相同残差、边界、回退和全程成本比较成熟算法。N14 的学习控制没有超过成熟解析 TRF。 |
| 结构感知稀疏优化 | Curtis/Powell/Reid 利用稀疏结构估计 Jacobian，Coleman/Moré 连接到图着色。PETSc MatFDColoring 和 Ceres 有成熟实现。[Curtis/Powell/Reid](https://doi.org/10.1093/imamat/13.1.117) · [Coleman/Moré](https://doi.org/10.1137/0720013) · [PETSc MatFDColoring](https://petsc.org/release/manualpages/Mat/MatFDColoring/) · [Ceres 求解器](https://ceres-solver.org/nnls_solving.html) | 颜色压缩需要实际残差依赖可分离。P96 的标量 Gram 与排斥合同必须保留耦合项。B3 仍做原 d+1 个求值，收益来自执行结构。 |
| 自动微分 | Baydin 等区分符号、数值和 AD。Ceres 提供 NumericDiff、AutoDiff 和显式 Jacobian，JAX 提供 jacfwd/jacrev、批映射与 x64 配置。[AD 综述](https://jmlr.org/papers/v18/17-468.html) · [Ceres 建模文档](https://ceres-solver.readthedocs.io/latest/nnls_modeling.html) · [Ceres 源码](https://github.com/ceres-solver/ceres-solver) · [JAX AD](https://docs.jax.dev/en/latest/automatic-differentiation.html) · [JAX x64](https://docs.jax.dev/en/latest/101/default_dtypes.html) | AD 可作换导数机制的强参照。距离截止、夹紧、边界及回退需独立约定。点导数更准确也不推出原生有限差分的位级轨迹。 |

## 三个最接近的同目标实现

1. **SciPy workers。** 版本化源码把构造出的扰动交给有序 map，按原次序消费再计算差商。若 worker 仍执行同一标量目标，可以保持各探针的参考算术，位级等价取决于具体进程、库环境和上下文。普通实现重复单目标流程，原生 maxfun 仍有越限语义。应用也可编写整组预算控制和专用 map 来覆盖 B3 的部分合同。冻结 P406 用 SciPy 1.15.3，现有数据不能推出 B3 快于新版 workers。[SciPy 发布说明](https://docs.scipy.org/doc/scipy-1.16.0/release/1.16.0-notes.html) · [原始版本源码](https://raw.githubusercontent.com/scipy/scipy/v1.16.0/scipy/optimize/_numdiff.py)
2. **普通 NumPy 向量化。** 用共享数组计算几何批，项内幂和算术由数组后端执行。P405 B1 用顺序累加，却只得到 23/51 轨迹一致与 24/51 CIF 字节一致。其完整时间点估计优于 B3。反向 C 累加对照进一步隔离点内顺序。普通向量批偏离参考轨迹和字节不自动等同物理质量退化。[B3 复核](W43_B3_Algorithm_Review.md)
3. **B3 保序实现。** 批化几何并复制串行参考的点内算术，给冻结求解器提供实际扰动分母、确定坐标顺序和显式停止合同。学术主张限定于 P96 的求解语义保持批化、预算反例、消融及独立端点证据。最强通用对照仍待补齐。

## 对原创性主张影响最大的已有工作

[SLICES 原论文](https://www.nature.com/articles/s41467-023-42870-7) 和 [作者实现](https://github.com/xiaohang007/SLICES) 已经给出从图初值到几何优化和势能精修的重构框架。论文应明确引用该框架和历史上游来源。项目冻结的 P96 版本、势函数和运行配置由项目原件界定，不把原论文的重构率移作本项目结果。

**最强质疑是通用库是否已经具备同样能力。** [SciPy 官方教程](https://docs.scipy.org/doc/scipy/tutorial/optimize.html) 已展示通过 map 接口集中处理一批扰动，并在 L-BFGS-B 下使用向量化目标。给 SciPy 编写这样的接口本身原创性很弱。应分别对照有序标量 map、教程式普通向量批和原 B3，并让通用对照获得相同的物理求值核算。若向量化 map 直接调用 B3 的有序归约，则该臂可用于划分接口与内核开销，且已含待测机制，不能充当独立基线。

**值得论证的增量**是针对固定 SLICES 目标，划清可重排的扰动维、必须匹配的单点项计算及归约、受限差分分母与完整梯度提交之间的边界，构造可验证的批求值过程。固定执行环境下，P401 的数值反例、P402 的局部扰动、P403 的预算见证和 P405 的完整收据使这条主张可以被证伪。仍需证明通用方案在相同正确性约束下能否以相近代价完成任务。未发现相同组合的直接证据不足以证明全球首创。[本地机制与不足](W43_B3_Algorithm_Review.md)

D4 的相近先例还有 [Gonzalez 的最远点遍历](https://www.sciencedirect.com/science/article/pii/0304397585902245) 及 [Carbonell 与 Goldstein 的 MMR](https://www.cs.cmu.edu/afs/cs/Web/People/jgc/publication/MMR_DiversityBased_Reranking_SIGIR_1998.pdf)。D4 的质量门、首项规则和回退流程会改变问题。已有先例的近似保证不能直接搬用，实测多样性收益也无法单独证明新选择算法的原创性。
