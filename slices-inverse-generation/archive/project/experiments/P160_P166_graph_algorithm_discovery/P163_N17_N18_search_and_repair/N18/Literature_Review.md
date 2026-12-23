# N18 最小编辑周期图纠错

访问时间 2026-12-03。这里记录最接近的机制及代码查证边界。

- Hart、Nilsson、Raphael，A Formal Basis for the Heuristic Determination of Minimum Cost Paths，1968。最优启发式搜索框架已知。当前半径 1 的启发排序未认证为一般 A* 实现。作者代码未核实。 [Hart、Nilsson、Raphael，A Formal Basis for the Heuristic Determination of Minimum Cost Paths，1968](https://doi.org/10.1109/TSSC.1968.300136)。[源码或核查入口](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.similarity.graph_edit_distance.html)。

- Xiao 等，SLICES，Nature Communications 2023。原生周期字符串检查及后台重建公开。修复需要显式证明 E2 变化和重新计算性质。 [Xiao 等，SLICES，Nature Communications 2023](https://www.nature.com/articles/s41467-023-42870-7)。[源码或核查入口](https://github.com/xiaohang007/SLICES)。
