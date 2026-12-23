# 相关工作与贡献边界

访问日期 2026-12-09。

| 已有方法 | 适用范围 | 本研究增加的约束 |
|---|---|---|
| L-BFGS-B | 在简单边界下用有限记忆拟牛顿优化 | 保留内核，约束物化探针预算与算术兼容。 [Byrd 等](https://epubs.siam.org/doi/10.1137/0916069) |
| 可复现 BLAS 与浮点求和 | 用分箱或固定累加器降低复杂归约对执行顺序的敏感性 | 目标是重现已有 P96 逐项运算的特定浮点结果。范围是同一实现与环境。 [Ahrens、Nguyen、Demmel](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2016/EECS-2016-121.html) |
| 原生数值差分 | SciPy 1.15.3 的 maxfun 对数值梯度允许滞后，外层联合回调看不到内部批探针 | 分别检验 native CHECK 的等语义与预算内完整 fg 的等物理评价协议。 [SciPy 文档](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.optimize.fmin_l_bfgs_b.html) |
| 结构化约束解码 | 用低开销前缀掩码约束语法 | 在 C2 固定后，依据已观测的周期图失败事件调整恢复与重抽。 [Beurer-Kellner 等](https://proceedings.mlr.press/v235/beurer-kellner24a.html) |
| 随机重启 | 新随机流重新求解，优化 Las Vegas 式复杂度 | 固定多结果预算下，比较局部见证与完整重启的合格唯一结构价值。 [Luby 等](https://www.cs.utexas.edu/~diz/pubs/speedup.pdf) |
