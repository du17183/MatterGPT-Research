# J10 Ragged Attention 与 C2 Sidecar

**STOP**。逐行启动抵消省 padding。FlashInfer 未装，不能将对照结果推广到成熟 ragged kernel。

- 新决策。将每行精确 seg offset 绑定 C2，测试分组无 pad 聚合，相同注意力定义。
- 主要对照。padded SDPA、无 pad 逐行；FlashInfer 未安装。
- 实测或档案回放。H20 用真实 KV 长度，padded SDPA→逐行无 padding 40.77→88.39 μs。
- 不确定度。3 组请求按 shape 分层
- 历史重叠。P107 SlotKV 混龄 padding；P280 真实调度回放。
- 源码。[gpu_pilots.py](../src/gpu_pilots.py) · [runtime_pilots.py](../src/runtime_pilots.py)。
- 原始产物。[gpu.csv](gpu.csv) · [pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
