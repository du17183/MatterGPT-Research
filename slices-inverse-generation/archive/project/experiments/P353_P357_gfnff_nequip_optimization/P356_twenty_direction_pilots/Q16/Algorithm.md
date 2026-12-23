# Q16 受保护的BFGS双秩一逆更新

仅当当前H数值正定且两次分母可控，以Sherman–Morrison连续更新；比对完整BFGS方向。O(d²)。旧方案边界见 P337 D18每步Cholesky，D20平移消元；本项比较跨迭代逆更新。本项使用冻结 P96 来源和 原生ASE方向与D18 Cholesky强参照。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [Updates](https://doi.org/10.1137/1031049) · [Eigen](https://geodesic.mathdoc.fr/item/NUMA_1978__31_132565/)
