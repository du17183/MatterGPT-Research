# P406 相关工作定位

核查日期 2026-12-09（北京时间）。相邻研究提供方法依据，本文贡献以在 SLICES/P96 的可验证新增机制为准。

| 已有方法 | 已解决 | 本文新增与边界 |
|---|---|---|
| SLICES / SLI2Cry | 周期图表示、几何初值、GFN-FF 拟合、势精修 | 批处理限于冻结 P96 的 Stage 2 目标与调用合同。保留结构定义和 GFN-FF/NequIP 各自地位。 |
| SciPy 向量化有限差分 | 以数组传入多点、沿方向自适应计算通用数值导数 | 使用固定 P96 单边差分、有界取点与实际分母，验证每行能重现调用历史。 |
| NumPy ufunc / sum | 数组逐元素计算及支持快速按轴规约 | 普通数组幂有与标量实现不同的舍入。sum 在部分条件走 pairwise。原 P400 NumPy 对照实际用 accumulate。 |
| Higham 的求和误差分析 | 比较求和顺序、舍入与精度 | 不追求替换原求和以提高精度，实验证明何时原执行契约需要重现。 |
| ReproBLAS | 给定条件下以分箱跨顺序复现结果 | 路径目标是在冻结环境复现原标量左折叠值和后续优化轨迹。 |
| L-BFGS-B / SciPy | 有界 quasi-Newton、线搜索、停止规则 | 保持原求解器，独立提供批量目标逐行记账及严格预算事务。 |

- [Xiao et al. SLICES, Nature Communications](https://pmc.ncbi.nlm.nih.gov/articles/PMC10622439/)
- [SciPy 1.15.3 批向量化数值导数](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.differentiate.derivative.html) · [SciPy 1.15.3 L-BFGS-B](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.optimize.fmin_l_bfgs_b.html) · [Byrd et al.](https://epubs.siam.org/doi/10.1137/0916069)
- [NumPy sum 的规约限制](https://numpy.org/doc/2.2/reference/generated/numpy.sum.html) · [Higham 1993](https://epubs.siam.org/doi/10.1137/0914050) · [Ahrens、Demmel、Nguyen ReproBLAS](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2016/EECS-2016-121.html)
