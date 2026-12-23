# I01 有限预算未来可达性

**INCONCLUSIVE**。无新增端点。仅有有限尾求解，未证全窗搜索成本或正向产出。

- 机制。短尾精确图闭合，预算下界加 DFS，UNKNOWN 不当作 NO
- 对照。冻结 C2、穷举 oracle、同有限预算 BFS
- 结果。48 条真实正例前缀、8 个负边界、7 个小域 oracle。有限尾状态结论与 BFS 一致。
- 不确定度。未报告
- 历史重叠。P166 N12；P173 F03
- 文献。P-GCD；TreeCoder。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[generation_pilots.py](../src/generation_pilots.py) · [strong_checks.py](../src/strong_checks.py)。
- 原始结果。[pilot.csv](pilot.csv) · [real_negative_controls.csv](real_negative_controls.csv) · [toy_oracle.csv](toy_oracle.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
