# Q06 原生线性代数线程的依赖验证

对同一个ABI输入选择不同共享库线程数，逐位检查并报告读到的并行后端。O(T(N))。旧方案边界见 P312和P313流水线调度；此处只测试一次native调用。本项使用冻结 P96 来源和 Threadpool one及原生ABI。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。native + 完整 P96 12 对 + 等两核资源实际执行。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)
