# Q14 短图CPU线程交叉成本

对同真图测1/2线程切换，验证同输出且计配置开销。O(model)。旧方案边界见 P279 CPU/GPU dispatch；此处无跨设备路由。本项使用冻结 P96 来源和 单线程同权重及原布局。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html) · [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html) · [FP](https://doi.org/10.1137/0914050)
