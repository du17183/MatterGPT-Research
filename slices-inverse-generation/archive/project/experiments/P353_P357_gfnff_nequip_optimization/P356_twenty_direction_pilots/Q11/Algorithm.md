# Q11 同一晶体内无边分量的力可分解性

按真实邻居图分量重建子结构合并F、E、stress。O(E+∑model(Ec))。旧方案边界见 P337 D19跨晶体拼批；此处拆同一晶体及应力。本项使用冻结 P96 来源和 additive compare with one model call。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。90 个真实图的入口筛查，候选计算触发数 0。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html) · [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html) · [FP](https://doi.org/10.1137/0914050)
