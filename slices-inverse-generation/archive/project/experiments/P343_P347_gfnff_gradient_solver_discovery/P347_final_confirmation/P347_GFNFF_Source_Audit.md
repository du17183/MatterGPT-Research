# GFN-FF 源码与 ABI

P96 使用 legacy86_overlay 放进去的参数文件、NBF 文本、20×nat 有序列表和有限域 27 像。每个进入该阶段的请求初始化一次，实际输出 blist、vbond、alist、vangl 和 metadata。Topology.from_nbf 用 try/finally 释放句柄，之后 Stage2 不持有此 calculator。Native 目标初始化内部的单独参数解析、原子对与周期像的细粒度代价没有可认证编译源码/插桩，保留 ABI 总时间。不能把文件读取次数或全部 native 开销归给参数解析。

独立 calculator 的 singlepoint 现成输出 energy+gradient+sigma，C ABI 必须提供三个输出缓冲，未找到该公开绑定的独立 energy-only 或 gradient-only 路径。Fortran engrad 符号与现成 OAM 型别不同；解析导数由该传统力势提供，外部包装未调用 SciPy 逐坐标差分或自动微分。坐标式 periodic constructor 和旧 topology-only 的参数适配入口不同。ASE 包装在物种或 PBC 改变重建句柄，cell 作为当前输入；对所有几何步的内部近邻更新频率不能由 Python 层判定。相同结构 ASE 属性读取已能从本次计算同时取得力、能量和应力。

[拓扑入口](@PROJECT_ROOT@/repositories/SLICES-v4.0.2/src/slices/_vendor/gfnff/topology.py#L42) · [原生符号](../logs/vendor_symbols.txt) · [ASE 缓存](@PROJECT_ROOT@/repositories/SLICES-v4.0.2/src/slices/_vendor/gfnff/ase_calculator.py#L81) · [GFN-FF 原文](https://doi.org/10.1002/anie.202004239) · [供应实现](https://github.com/pprcht/gfnff)

 [CPU 原生联合接口实测](../P343_gfnff_source_audit/P343_Vendor_Probe_Summary.md)
