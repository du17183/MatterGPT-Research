# J12 精确中断与恢复

**ENGINEERING_ONLY**。间隔恢复换取更小快照，恢复时间不赢全快照。真实交易恢复、跨设备迁移和 I/O 未计。

- 新决策。阶段锚点完整 C2 checkpoint 加尾部重放和计数 RNG，KV 仅容量走查。
- 主要对照。完整前缀重放、全量保存、Offload 参考。
- 实测或档案回放。18 目标真实 CPU KV+RNG 恢复，六个位置 logits 逐位相同。BOS 重放/全保存/间隔保存恢复中位 33.71/1.64/6.16 ms。
- 不确定度。-308.46% [-355.96%, -264.74%] 相对全快照
- 历史重叠。P290 N01 未执行；不等同 I04 生成修复。
- 源码。[runtime_pilots.py](../src/runtime_pilots.py)。
- 原始产物。[live_restore_cpu.csv](live_restore_cpu.csv) · [pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
