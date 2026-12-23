# J18 GPU 周期几何验证

**STOP**。当前样本简单，精确枚举更贵。完整 P96 geometry 和复杂斜格点吞吐未证明。

- 新决策。用 ||L⁻¹||_F 给全格点枚举有限球界，解析斜晶胞加护栏。
- 主要对照。Pymatgen、ASE 实现、GPU 27 镜像。
- 实测或档案回放。108 个真实 CIF 选定原子对。H20 界内精确枚举最大误差 1.78e-15 Å。27 邻域 GPU→精确 72.45→221.61 μs。斜晶胞边界例真距离 0.542712 Å，27 镜像在两种胞基下给 0.694072 和 1.454144 Å。
- 不确定度。-155.00% [-216.75%, -93.02%] 相对 27 镜像
- 历史重叠。P96 geometry_constraints 不同尺寸护栏。
- 源码。[new_kernels.cu](../src/new_kernels.cu) · [geometry_pilots.py](../src/geometry_pilots.py) · [confirmation_gpu.py](../src/confirmation_gpu.py)。
- 原始产物。[edge_cases_gpu.json](edge_cases_gpu.json) · [gpu.csv](gpu.csv) · [pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
