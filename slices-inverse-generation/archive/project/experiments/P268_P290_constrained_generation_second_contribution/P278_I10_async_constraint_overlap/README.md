# I10 约束与前向异步重叠

**BUDGET_LIMITED**。CPU 状态重放；未记录真实 logits top-k 或 CUDA 重叠时间。

- 机制。条件候选下一状态预计算，只提交实际选择分支
- 对照。同步 C2、原始 next-mask、普通异步
- 结果。2296 个真实位置；排序前四合法候选覆盖实际选择 41.46%。
- 不确定度。未报告
- 历史重叠。P173 T01 离线流水，不等同于 token 内重叠
- 文献。XGrammar；SGLang。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[infra_pilots.py](../src/infra_pilots.py)。
- 原始结果。[pilot.csv](pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
