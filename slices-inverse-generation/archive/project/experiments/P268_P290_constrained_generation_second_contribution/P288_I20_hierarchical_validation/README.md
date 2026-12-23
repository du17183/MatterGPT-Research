# I20 风险控制逐级验证

**DATA_BLOCKED**。安全门为 10%；现有校准目标不足，观察到的代价也阻止提前拒绝。

- 机制。Val 冻结便宜图风险分；按目标假拒绝概率控制送检
- 对照。L1/L2原生全验，长度阈值，重复作业缓存
- 结果。Discovery 便宜规则拒绝 6 个候选；6 个本可合格。12 目标下即使 0 次假拒，单侧上限仍为 22.09%。
- 不确定度。单侧精确上界；表含实测情况
- 历史重叠。P173 T02 与 P166 N19；只算已有缓存之外的作业
- 文献。Conformal Risk Control。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[reliability_pilots.py](../src/reliability_pilots.py)。
- 原始结果。[pilot.csv](pilot.csv) · [policy_lock.json](policy_lock.json) · [rejected_requests.csv](rejected_requests.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
