# Q10 原子周期重包裹时邻接电压传输

若r'_i=r_i+s_iA，取t'=t+s_i-s_j，测试集合及模型。O(E)。旧方案边界见 P337 D17位移skin；本项只针对整数规约。本项使用冻结 P96 来源和 改坐标后从头建图。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。实际 NequIP 调用和 928 帧对机会筛查。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html) · [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html) · [FP](https://doi.org/10.1137/0914050)
