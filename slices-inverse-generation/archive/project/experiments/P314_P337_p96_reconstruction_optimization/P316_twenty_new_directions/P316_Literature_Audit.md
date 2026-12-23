# 20 项方向的文献和源码定位
核查日期为 2026-12-08。阅读公开原文、文档或入口与本地活跃源码，文献扫描范围限于最接近机制。

## D01 保序根路径共享

- 原文分阶段重建；现用代码的 Stage3 是 OAM-S。 [SLICES](https://www.nature.com/articles/s41467-023-42870-7)
- 共享前缀和扫描已有；FP64 固定左折叠要求不能随意结合。 [Blelloch，Prefix Sums](https://www.cs.cmu.edu/afs/cs.cmu.edu/project/scandal/public/papers/CMU-CS-90-190.html)
- 求和顺序影响舍入；端到端有限差分敏感性另测。 [Higham，Floating Point Summation](https://doi.org/10.1137/0914050)

## D02 稀疏目标保序累加

- 原文分阶段重建；现用代码的 Stage3 是 OAM-S。 [SLICES](https://www.nature.com/articles/s41467-023-42870-7)
- 求和顺序影响舍入；端到端有限差分敏感性另测。 [Higham，Floating Point Summation](https://doi.org/10.1137/0914050)
- 数值 Python 的编译下沉已有。当前实测为 C 与 NumPy。 [Guelton 等，Pythran](https://doi.org/10.1088/1749-4680/8/1/014001)

## D03 差分弧列秩一更新

- Stage2 的 SciPy L-BFGS-B 与 Stage3 ASE BFGS 分开。 [Byrd 等，Bound Constrained Optimization](https://doi.org/10.1137/0916069)
- 正式 Stage2 的逐轴盒差分和停止条件固定。 [SciPy 数值微分源码](https://github.com/scipy/scipy/blob/main/scipy/optimize/_numdiff.py)
- 已有浮点误差、条件性和残差分析。 [Higham，Accuracy and Stability](https://doi.org/10.1137/1.9780898718027)

## D04 有限差分盒活跃集证书

- skin 与失效界已有。D17 检验变胞奇异值界。 [GROMACS Verlet buffer](https://manual.gromacs.org/documentation/2024.5/manual-2024.5.pdf)
- BFGS、ExpCellFilter、近邻及缓存为实际本地对照。 [ASE optimization](https://wiki.fysik.dtu.dk/ase/ase/optimize.html)
- 已有浮点误差、条件性和残差分析。 [Higham，Accuracy and Stability](https://doi.org/10.1137/1.9780898718027)

## D05 差分槽批量张量化

- 正式 Stage2 的逐轴盒差分和停止条件固定。 [SciPy 数值微分源码](https://github.com/scipy/scipy/blob/main/scipy/optimize/_numdiff.py)
- 稠密 BLAS 是路径矩阵和 Gram 强基线。 [Netlib LAPACK DGEMM](https://netlib.org/lapack/explore-html/dd/d09/group__gemm_ga1e899f8453bcbfde78e91a86a2dab984.html)
- 数值 Python 的编译下沉已有。当前实测为 C 与 NumPy。 [Guelton 等，Pythran](https://doi.org/10.1088/1749-4680/8/1/014001)

## D06 优化器重复试探精确记忆

- Stage2 的 SciPy L-BFGS-B 与 Stage3 ASE BFGS 分开。 [Byrd 等，Bound Constrained Optimization](https://doi.org/10.1137/0916069)
- 固定精确键的缓存是已有实现。 [Python LRU cache](https://docs.python.org/3/library/functools.html#functools.lru_cache)
- 循环不变量外移已有。 [LLVM，Loop Invariant Code Motion](https://releases.llvm.org/19.1.0/docs/Passes.html#licm-loop-invariant-code-motion)

## D07 度量种类缓存

- 循环不变量外移已有。 [LLVM，Loop Invariant Code Motion](https://releases.llvm.org/19.1.0/docs/Passes.html#licm-loop-invariant-code-motion)
- Stage2 的 SciPy L-BFGS-B 与 Stage3 ASE BFGS 分开。 [Byrd 等，Bound Constrained Optimization](https://doi.org/10.1137/0916069)
- 数值 Python 的编译下沉已有。当前实测为 C 与 NumPy。 [Guelton 等，Pythran](https://doi.org/10.1088/1749-4680/8/1/014001)

## D08 零影响变量消元

- 已有稀疏模式和 Jacobian 压缩。 [ColPack 稀疏微分](https://github.com/CSCsw/ColPack)
- 正式 Stage2 的逐轴盒差分和停止条件固定。 [SciPy 数值微分源码](https://github.com/scipy/scipy/blob/main/scipy/optimize/_numdiff.py)
- 稠密 BLAS 是路径矩阵和 Gram 强基线。 [Netlib LAPACK DGEMM](https://netlib.org/lapack/explore-html/dd/d09/group__gemm_ga1e899f8453bcbfde78e91a86a2dab984.html)

## D09 保序有界邻接表

- 原文分阶段重建；现用代码的 Stage3 是 OAM-S。 [SLICES](https://www.nature.com/articles/s41467-023-42870-7)
- 有限拓扑、PBC 和静电域可改变目标。 [Spicher 与 Grimme，GFN-FF](https://doi.org/10.1002/anie.202004239)
- 稀疏存储与邻接迭代是成熟算法。 [Davis，SuiteSparse:GraphBLAS](https://people.engr.tamu.edu/davis/publications_files/toms_graphblas.pdf)

## D10 无文本拓扑入参

- 有限拓扑、PBC 和静电域可改变目标。 [Spicher 与 Grimme，GFN-FF](https://doi.org/10.1002/anie.202004239)
- 使用本地封存 topology.py、_lib.py 和动态符号认定 ABI。 [GFN-FF 实现](https://github.com/pprcht/gfnff)
- 稀疏存储与邻接迭代是成熟算法。 [Davis，SuiteSparse:GraphBLAS](https://people.engr.tamu.edu/davis/publications_files/toms_graphblas.pdf)

## D11 带方向优先的目标槽连接

- 原文分阶段重建；现用代码的 Stage3 是 OAM-S。 [SLICES](https://www.nature.com/articles/s41467-023-42870-7)
- 有限拓扑、PBC 和静电域可改变目标。 [Spicher 与 Grimme，GFN-FF](https://doi.org/10.1002/anie.202004239)
- 已有 exact-key join。D11 的额外约束为正向优先、首条命中和角顺序。 [PostgreSQL Hash Join](https://github.com/postgres/postgres/blob/master/src/backend/executor/nodeHashjoin.c)

## D12 商图原生周期拓扑初始化

- 有限拓扑、PBC 和静电域可改变目标。 [Spicher 与 Grimme，GFN-FF](https://doi.org/10.1002/anie.202004239)
- 使用本地封存 topology.py、_lib.py 和动态符号认定 ABI。 [GFN-FF 实现](https://github.com/pprcht/gfnff)
- 原文分阶段重建；现用代码的 Stage3 是 OAM-S。 [SLICES](https://www.nature.com/articles/s41467-023-42870-7)

## D13 有限拓扑分量去旁观节点

- 有限拓扑、PBC 和静电域可改变目标。 [Spicher 与 Grimme，GFN-FF](https://doi.org/10.1002/anie.202004239)
- 全局电荷约束已有；本地剪裁影响要实测。 [Grimme Lab Multicharge](https://github.com/grimme-lab/multicharge)
- 树、DFS 和连通分量有经典先例。 [Tarjan，Depth-First Search](https://doi.org/10.1137/0201010)

## D14 原参数签名严格跨请求去重

- 拓扑同构仅可检索候选，不能证明有序 NBF 或势输出相等。 [Junttila 与 Kaski，Bliss](https://users.aalto.fi/~tjunttil/bliss/)
- 固定精确键的缓存是已有实现。 [Python LRU cache](https://docs.python.org/3/library/functools.html#functools.lru_cache)
- 原文分阶段重建；现用代码的 Stage3 是 OAM-S。 [SLICES](https://www.nature.com/articles/s41467-023-42870-7)

## D15 目标槽驱动 native 输出裁剪

- 有限拓扑、PBC 和静电域可改变目标。 [Spicher 与 Grimme，GFN-FF](https://doi.org/10.1002/anie.202004239)
- 使用本地封存 topology.py、_lib.py 和动态符号认定 ABI。 [GFN-FF 实现](https://github.com/pprcht/gfnff)
- 稀疏存储与邻接迭代是成熟算法。 [Davis，SuiteSparse:GraphBLAS](https://people.engr.tamu.edu/davis/publications_files/toms_graphblas.pdf)

## D16 同状态力应力请求合并

- BFGS、ExpCellFilter、近邻及缓存为实际本地对照。 [ASE optimization](https://wiki.fysik.dtu.dk/ase/ase/optimize.html)
- 本地 OAM-S 的逐图字段见冻结 ASE 入口；源码 https://github.com/mir-group/nequip 。 [Batzner 等，NequIP](https://arxiv.org/abs/2101.03164)
- 固定精确键的缓存是已有实现。 [Python LRU cache](https://docs.python.org/3/library/functools.html#functools.lru_cache)

## D17 可证周期邻域复用

- skin 与失效界已有。D17 检验变胞奇异值界。 [GROMACS Verlet buffer](https://manual.gromacs.org/documentation/2024.5/manual-2024.5.pdf)
- BFGS、ExpCellFilter、近邻及缓存为实际本地对照。 [ASE optimization](https://wiki.fysik.dtu.dk/ase/ase/optimize.html)
- 本地 OAM-S 的逐图字段见冻结 ASE 入口；源码 https://github.com/mir-group/nequip 。 [Batzner 等，NequIP](https://arxiv.org/abs/2101.03164)

## D18 正定 BFGS 免对角化

- BFGS、ExpCellFilter、近邻及缓存为实际本地对照。 [ASE optimization](https://wiki.fysik.dtu.dk/ase/ase/optimize.html)
- Stage2 的 SciPy L-BFGS-B 与 Stage3 ASE BFGS 分开。 [Byrd 等，Bound Constrained Optimization](https://doi.org/10.1137/0916069)
- 已有浮点误差、条件性和残差分析。 [Higham，Accuracy and Stability](https://doi.org/10.1137/1.9780898718027)

## D19 同权批量图属性执行

- 本地 OAM-S 的逐图字段见冻结 ASE 入口；源码 https://github.com/mir-group/nequip 。 [Batzner 等，NequIP](https://arxiv.org/abs/2101.03164)
- BFGS、ExpCellFilter、近邻及缓存为实际本地对照。 [ASE optimization](https://wiki.fysik.dtu.dk/ase/ase/optimize.html)
- block-diagonal 图批处理已有。能量、力和应力须正确解包。 [PyTorch Geometric batching](https://pytorch-geometric.readthedocs.io/en/latest/advanced/batching.html)

## D20 平移零空间约化

- BFGS、ExpCellFilter、近邻及缓存为实际本地对照。 [ASE optimization](https://wiki.fysik.dtu.dk/ase/ase/optimize.html)
- Stage2 的 SciPy L-BFGS-B 与 Stage3 ASE BFGS 分开。 [Byrd 等，Bound Constrained Optimization](https://doi.org/10.1137/0916069)
- 已有浮点误差、条件性和残差分析。 [Higham，Accuracy and Stability](https://doi.org/10.1137/1.9780898718027)
