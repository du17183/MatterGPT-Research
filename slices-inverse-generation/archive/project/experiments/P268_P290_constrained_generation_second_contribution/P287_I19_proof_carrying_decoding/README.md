# I19 携带证明的 C2 转移

**STOP**。完整集合见证与前缀绑定可行，验证本身已慢于完整解析。

- 机制。前缀绑定+完全合法集合见证，含补集，独立验证
- 对照。普通 C2、完整重新解析与 mask 检查
- 结果。809 份 47 B 证书，2,427 次注入均拒绝；生成 7.93、验证 46.40、完整解析 34.92 μs（各自中位）。
- 不确定度。耗时描述；未报告 CI
- 历史重叠。P173 F01 已闭合绕行证书代价
- 文献。Proof-Carrying Code；Machine-Checked GCD。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[reliability_pilots.py](../src/reliability_pilots.py)。
- 原始结果。[pilot.csv](pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
