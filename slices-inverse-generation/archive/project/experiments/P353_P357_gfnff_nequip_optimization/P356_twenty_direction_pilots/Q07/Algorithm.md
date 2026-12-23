# Q07 单槽相邻变更对非邻接参数的敏感性

删一个互反NBF邻接槽，检查不接触该边的导出键变化，否证局部更新前提。O(T(N))。旧方案边界见 P339依赖DAG，P349优化目标支撑；此处是vendor拟合。本项使用冻结 P96 来源和 GFN同一NBF全量初始化。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)
