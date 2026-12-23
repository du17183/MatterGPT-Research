# Q19 原生初始化成本预估驱动任务排序

用可观察的NBF atom数和边统计作成本代理，测固定分配下的保守吞吐上界。O(N log N)。旧方案边界见 P312 Backpressure、P17 work stealing、P313流水线；不安排系统重跑。本项使用冻结 P96 来源和 同CPU请求真实耗时trace重放。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。使用真实请求计时重放；调度器实体未运行。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Parallel](https://aiichironakano.github.io/cs653/Plimpton-MD-JCP95.pdf)
