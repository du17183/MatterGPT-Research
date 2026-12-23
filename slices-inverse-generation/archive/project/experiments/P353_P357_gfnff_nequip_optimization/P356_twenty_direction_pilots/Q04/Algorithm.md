# Q04 原生拓扑输出调用者缓冲区复用

仅在全量覆盖证据下复用四个已分配缓冲区，逐字节核对；O(B+A) native copy。旧方案边界见 P337 D15裁剪行，P339缓存函数值；此处每次写全量。本项使用冻结 P96 来源和 同ABI重新分配数组。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)
