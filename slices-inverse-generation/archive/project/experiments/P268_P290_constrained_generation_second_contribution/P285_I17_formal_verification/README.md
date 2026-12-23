# I17 周期图形式验证

**STOP**。检查覆盖可作为验证附录。未提供端到端证明或额外发现。

- 机制。独立语法和已完成三元组解析，有限小域与真实前缀差分
- 对照。C2 原实时 mask、独立参考解析
- 结果。41,385 真实前缀与 87 小域状态差分无不一致。
- 不确定度。描述性覆盖；状态有相关性
- 历史重叠。P173 F03；不是完整定理或几何认证
- 文献。Machine-Checked GCD Lean4。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[reliability_pilots.py](../src/reliability_pilots.py)。
- 原始结果。[pilot.csv](pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
