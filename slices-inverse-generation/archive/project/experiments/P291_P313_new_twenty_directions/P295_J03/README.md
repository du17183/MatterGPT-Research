# J03 约束敏感 KV 量化

**STOP**。数值回放仅量化重编码。未观测到此短窗系统的实际显存瓶颈，停止扩量。

- 新决策。按关键端点相位延长高精度尾，压缩旧 K/V，比较 KL。
- 主要对照。FP16、INT8、KIVI 类非对称诊断；KVTuner KVmix 文献非实跑。
- 实测或档案回放。实测 FP32 KV slab 峰值 19.50 MiB。非对称 2bit 的平均 TV 0.1102，相位尾混合 0.0188。
- 不确定度。36 个目标读出
- 历史重叠。P107 SlotKV；P290 I12 调度非精度。
- 源码。[model_pilots.py](../src/model_pilots.py)。
- 原始产物。[pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
