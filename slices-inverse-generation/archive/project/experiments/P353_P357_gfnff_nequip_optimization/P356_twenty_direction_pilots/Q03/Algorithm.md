# Q03 拓扑分量独立原生初始化

按NBF无向分量分别初始化和回映所有行；必要条件是参数不跨分量耦合。O(N+K+∑T(Nc))。旧方案边界见 P337 D13裁掉旁观节点；此处导出全分量且检验耦合。本项使用冻结 P96 来源和 单次完整 native 从NBF。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)
