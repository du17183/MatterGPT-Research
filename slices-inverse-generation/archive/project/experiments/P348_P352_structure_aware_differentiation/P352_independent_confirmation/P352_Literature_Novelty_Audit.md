# 相关算法与重复性

公开文献和本地源码核对日期 2026-12-08。稀疏 Jacobian 压缩在列不同行重叠时成立。本地实际冲突图全完备。 [Coleman 与 Moré](https://doi.org/10.1137/0604041)

自动微分、VJP 和反向传播已有成熟理论。历史 P6 已实现这一目标的 analytic 与 Torch AD，因此仅复用完整优化的公平强对照。 [Baydin 等](https://jmlr.org/papers/v18/17-468.html)

批次运行有序矩阵、各 lane 标量累加和同一 SciPy 原生步长可以减少 CPU 调度与循环开销。P337 D05 小测已有批 Gram 路径、D02 已有有序 C 步。当前给出了合成的实际 P96 证据，成熟批处理仍覆盖核心。L-BFGS-B 与现用源码都构成方法边界。 [Byrd 等](https://doi.org/10.1137/0916069) · [SciPy 1.15.3](https://github.com/scipy/scipy/blob/v1.15.3/scipy/optimize/_numdiff.py) · [浮点累加](https://doi.org/10.1137/0914050)

P347 Euler 依赖均匀 metric 齐次性省一轴，本轮仍计算每轴，没有复跑该机制。GFN 拓扑参数仍不会取代数值几何目标。 [SLICES 原文](https://www.nature.com/articles/s41467-023-42870-7)
