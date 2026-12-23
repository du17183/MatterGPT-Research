# J09 动态 CUDA Graph Plan Buffer

**STOP**。动态 Plan Buffer 与 PolyGraph 核心同构。可用工程复现，无法申报独立算法。

- 新决策。固定指针最大 grid，设备侧 plan[active,slot] 守卫。
- 主要对照。同一 kernel eager、固定图与已公开 PolyGraph。
- 实测或档案回放。最大形状静态图的 eager→replay 中位 17.73→8.05 μs，容量越界不写。
- 不确定度。单 kernel 合成 payload
- 历史重叠。P107 active row；P290 I12 旧调度性能。
- 源码。[new_kernels.cu](../src/new_kernels.cu) · [runtime_pilots.py](../src/runtime_pilots.py) · [gpu_pilots.py](../src/gpu_pilots.py)。
- 原始产物。[gpu.csv](gpu.csv) · [pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
