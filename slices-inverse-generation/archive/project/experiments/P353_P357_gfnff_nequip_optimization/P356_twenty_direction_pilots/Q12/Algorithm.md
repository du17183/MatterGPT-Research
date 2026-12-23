# Q12 固定接收端组内的边顺序低位敏感性

只反转接收端相同的边，检查同图的能量力应力。O(E)。旧方案边界见 P327固定模型缓存，P337 D19批归约；本项只改段内序。本项使用冻结 P96 来源和 matscipy原顺序同权重。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html) · [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html) · [FP](https://doi.org/10.1137/0914050)
