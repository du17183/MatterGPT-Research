# I12 C2 感知连续批处理

**BUDGET_LIMITED**。新调度未独立 GPU 运行；历史 B3 负例保留。

- 机制。以真实记录 replay 对比 closure 复杂度调度和活跃行 B2
- 对照。原静态、B1 活跃行、B2 连续及老 B3
- 结果。重放 720 条旧真实计时；历史 B3 比 B2 约慢 5–6%。
- 不确定度。新对照未测
- 历史重叠。P107/P108 已测 B3，禁止重命名
- 文献。Orca；PagedAttention；Sarathi。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[infra_pilots.py](../src/infra_pilots.py)。
- 原始结果。[historical_batch_replay.csv](historical_batch_replay.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
