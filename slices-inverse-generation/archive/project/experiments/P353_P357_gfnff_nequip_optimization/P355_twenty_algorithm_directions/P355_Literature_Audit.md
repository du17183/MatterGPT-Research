# 文献和实现边界

核查日期 2026-12-09。GFN topology 的 NBF 补丁是实际锁定接口，原论文介绍力场用途，不能替代对 P96 目标的源码核查。周期邻接枚举和 Verlet 已是成熟技术，NequIP 原生计算的能量与力关联及两层卷积以冻结模型为准。BFGS 的对称低秩谱更新与逆更新有经典结果，本文这里只评估冻结精修中的适用性和开销。CPU 调度和并行设置已有工程先例。此次检索范围为最接近的机制和 upstream 源码，没有声称正式的全球查新。

- [GFN](https://doi.org/10.1002/anie.202004239)
- [SLICES](https://www.nature.com/articles/s41467-023-42870-7)
- [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)
- [ASE](https://docs.ase-lib.org/ase/optimize.html)
- [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html)
- [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html)
- [NequIP](https://www.nature.com/articles/s41467-022-29939-5)
- [API](https://nequip.readthedocs.io/en/develop/api/ase.html)
- [Updates](https://doi.org/10.1137/1031049)
- [Eigen](https://geodesic.mathdoc.fr/item/NUMA_1978__31_132565/)
- [Parallel](https://aiichironakano.github.io/cs653/Plimpton-MD-JCP95.pdf)
- [FP](https://doi.org/10.1137/0914050)
