# Q09 倒易方向界的精确周期邻接枚举

|Δf_k+t_k|≤r‖A⁻¹[:,k]‖ 后精确复核，以真实 cutoff 判定。O(N²R)。旧方案边界见 P337 D17跨步skin；此处构建新邻居且无缓存。本项使用冻结 P96 来源和 原始matscipy及同一checkpoint图。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html) · [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html) · [FP](https://doi.org/10.1137/0914050)
