# Q01 按可行区间直接枚举中心超胞边

I_e=∏([-1,1]∩([-1,1]-t_e))，按原槽序合并。O(E+K log K)。旧方案边界见 P337 D09稳定CSR，后者仍物化27E掩码。本项使用冻结 P96 来源和 实现D09 stable CSR。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)
