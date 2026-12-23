# I06 状态自适应解码

**STOP**。预设熵规则未超过普通 top-p。无证据扩到正式 Cohort。

- 机制。冻结真实尾部按合法集熵选择贪心或 top-p，比较同支持的静态策略
- 对照。固定贪心、固定 top-p、C2
- 结果。固定真实尾可行质量：贪心 0.9167，top-p 0.9262，熵策略 0.9262。
- 不确定度。未报告
- 历史重叠。P153 N01/N03；不复用普通 UCB
- 文献。 TreeCoder；P-GCD/PPL。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[generation_pilots.py](../src/generation_pilots.py)。
- 原始结果。[pilot.csv](../P270_I02_completion_probability/pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
