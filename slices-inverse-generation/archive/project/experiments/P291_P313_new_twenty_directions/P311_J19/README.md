# J19 残差证书混合精度几何求解

**STOP**。逆范数证书的成本高于直接求解。固定一次 refinement 更便宜但仍需误差护栏。

- 新决策。FP32 解后用残差乘精确保守逆范数上界，不满足则回退 FP64。
- 主要对照。FP64、FP32、固定一次精化。
- 实测或档案回放。102 个 P96 forest 实际线性系统，9/102 取得证书。FP64/证书含回退中位 31.3/126.4 μs。
- 不确定度。-311.92% [-331.74%, -291.57%] 相对 FP64
- 历史重叠。P96 matrix_solver，P6/P7 优化器成本。
- 源码。[geometry_pilots.py](../src/geometry_pilots.py)。
- 原始产物。[pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
