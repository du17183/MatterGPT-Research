# I16 动态 Token 预算

**INCONCLUSIVE**。UCB 基线差值不足，区间跨零，未开留出。记录了 P96 成本，资源并未完全匹配。

- 机制。等 6000 个逻辑 token，以目标配额及已观测成本/收益换配额
- 对照。等配额、普通 UCB、同历史数据
- 结果。每臂固定 6000 token；预算反馈相对配额 +4.25 pp，相对普通 UCB +0.52 pp。
- 不确定度。配额 [−1.22, 11.89] pp；UCB [−0.87, 2.34] pp
- 历史重叠。P153 N01；P218 AR 分支搜索
- 文献。Snell Test-time Compute。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[confirm.py](../src/confirm.py) · [infra_pilots.py](../src/infra_pilots.py)。
- 原始结果。[chosen_requests.csv](chosen_requests.csv) · [equal_token_effects.csv](equal_token_effects.csv) · [equal_token_replay.csv](equal_token_replay.csv) · [pilot.csv](pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
