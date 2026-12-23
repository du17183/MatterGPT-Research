# Q17 实测联合位移的初始力能量预测边界

用原始S势F、σ外推真实相邻状态能量，检验临界数值筛选的方向一致。O(N)加成对诊断。旧方案边界见 P290多层约束不使用精修状态，P337 D16同状态缓存。本项使用冻结 P96 来源和 两点原生OAM-S联合预测。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Parallel](https://aiichironakano.github.io/cs653/Plimpton-MD-JCP95.pdf)
