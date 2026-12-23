# Q15 负谱修补的BFGS方向

以H直接求解并对负本征空间修正符号，比较真实H方向。O(d³)。旧方案边界见 P337 D18只覆盖正定H；本项含负谱，不调优化器。本项使用冻结 P96 来源和 ASE完整eigh和历史D18。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [Updates](https://doi.org/10.1137/1031049) · [Eigen](https://geodesic.mathdoc.fr/item/NUMA_1978__31_132565/)
