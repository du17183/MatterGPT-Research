# J07 带上界证书的合法精确 Top-K

**STOP**。在 dense 固定输出上添加读入，没有相对 Radix 或 torch.topk 的强新杠杆。GPU 只计公开对照。

- 新决策。分块上界按字典序与 kth 保留者比较，要认证还需全块 max。
- 主要对照。稳定排序、torch.topk 与 radix 公开实现。
- 实测或档案回放。1282 真行与稳定排序完全一致。块认证扫描 23829 个合法值后仍需检查 20906 候选。
- 不确定度。精确功能；无新 GPU 性能
- 历史重叠。P290 I07 先稀疏输出，不做筛选认证。
- 源码。[runtime_pilots.py](../src/runtime_pilots.py) · [gpu_pilots.py](../src/gpu_pilots.py)。
- 原始产物。[gpu.csv](gpu.csv) · [pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
