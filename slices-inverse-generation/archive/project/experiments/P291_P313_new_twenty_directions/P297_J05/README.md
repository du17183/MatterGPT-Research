# J05 C2 验证 Jacobi Block

**INCONCLUSIVE**。只有冻结权重的 block 诊断；未越过普通 AR，未移植训练型 Jacobi Forcing。

- 新决策。对提议块逐位置重建合法集，直到首个分歧，证明 Greedy 已接受前缀。
- 主要对照。普通 AR、无训练 Jacobi 点，公开 Jacobi Forcing 无同任务权重。
- 实测或档案回放。真实 12 目标，Greedy 普通 48、无训练块验证 56 次前向，首轮验证 11 个位置。
- 不确定度。无训练、无 sampling 等价
- 历史重叠。P33 投机与 P46 K2 多头训练；P270 仅末尾概率。
- 源码。[model_pilots.py](../src/model_pilots.py)。
- 原始产物。[pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
