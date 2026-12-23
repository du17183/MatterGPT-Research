# J14 SIMD CPU Parser

**CONDITIONAL GO**。只验证 mask 热路径，完整 parser、跨设备以及生产桥接时间未通过；经典 SIMD 适配原创性弱。

- 新决策。并行 8 端点覆盖下界，按合法位批处理 set bit，原生状态仍保留。
- 主要对照。现有优化 scalar C++、向量化；GPU 正式兼容未测。
- 实测或档案回放。P259 留出 11342 个 mask 位步全相同。12 目标 AVX2 相对优化 scalar C++ 降 58.23% [56.23%, 60.14%]。
- 不确定度。58.23% [56.23%, 60.14%] 热路径
- 历史重叠。P290 I08 是 CUDA 状态、I14 是状态复用。
- 源码。[c2_simd.cpp](../src/c2_simd.cpp) · [export_independent.py](../src/export_independent.py)。
- 原始产物。[pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
