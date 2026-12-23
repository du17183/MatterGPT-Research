# Q13 周期消息传播的实测可截断范围

计算单节点扰动前后的模型响应与h跳外的变化，明确能量梯度依赖。O(E+2model)。旧方案边界见 P308增量CIF，P339DAG；此处模型感受野的认证前置。本项使用冻结 P96 来源和 相同势两次全图预测。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实正向两次 + 模型层数与邻接包络界。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html) · [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html) · [FP](https://doi.org/10.1137/0914050)
