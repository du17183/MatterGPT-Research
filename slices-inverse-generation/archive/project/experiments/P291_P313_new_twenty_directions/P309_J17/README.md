# J17 Work-Stealing CIF 重建

**INCONCLUSIVE**。理想重放对动态 FIFO 几乎持平；未做 NUMA/活体进程池或 worker 利用率独立测试。

- 新决策。每 worker 一队列，本地空则窃队末，所有服务不删。
- 主要对照。serial、静态池、共享 FIFO。
- 实测或档案回放。使用实际保留的 P96 服务时间，4 worker 的 FIFO→WorkStealing 事件重放 43.28→43.05 s。
- 不确定度。0.38% [-1.82%, 2.41%]；3 工作负载，探索性
- 历史重叠。P173 T01 流水开销，P290 I15 单队列。
- 源码。[geometry_pilots.py](../src/geometry_pilots.py)。
- 原始产物。[pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
