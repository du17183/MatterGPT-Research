# Q20 原生细化零步的投影力证书

U=Ase ExpCellFilter.get_forces，‖U‖row,max与原fmax比，核实调度是否本已零步。O(N)加真实力。旧方案边界见 P337 D16同态缓存；这里检查XYZ与cell联合收敛。本项使用冻结 P96 来源和 原生 ASE Optimizer.converged。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Parallel](https://aiichironakano.github.io/cs653/Plimpton-MD-JCP95.pdf)
