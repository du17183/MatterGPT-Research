# J16 增量 SLICES-to-CIF

**STOP**。解析更慢；缺跨后缀可重用的连续几何，未改 P96 或重建新 CIF。

- 新决策。每完成一边更新规范端点与平移标号，多重边留存；独立段解析复核。
- 主要对照。全量 parser、现有 P96、增量 parser。
- 实测或档案回放。108 个冻结请求的完整周期边集合与独立全量解析一致 108/108；中位 212.6 vs 52.3 μs。
- 不确定度。结构解析描述
- 历史重叠。P96 full rebuild；P123 多重边与 P124 规约。
- 源码。[geometry_pilots.py](../src/geometry_pilots.py)。
- 原始产物。[pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
