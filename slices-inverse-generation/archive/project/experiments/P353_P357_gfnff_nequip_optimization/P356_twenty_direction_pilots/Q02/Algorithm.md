# Q02 不可变参数文件的内存驻留

保持文件内容与参数模式，比较同字节文件的 memfd 路径，初始化仍执行。O(B)一次复制。旧方案边界见 P337 D10绕过NBF文本，D14复用真实输出。本项使用冻结 P96 来源和 同原参数路径 native。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)
