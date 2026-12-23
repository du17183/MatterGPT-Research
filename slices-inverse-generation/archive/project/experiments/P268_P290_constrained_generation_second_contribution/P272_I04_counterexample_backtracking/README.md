# I04 反例驱动回退

**STOP**。末尾单编辑先导未压过完整重抽，三臂成本不同，强对照增量未建立。

- 机制。原生失败末三事件中最小 witness 位置，严格保持后缀及 terminal 检查
- 对照。同池随机位置编辑及新鲜全 C2 重抽
- 结果。witness 3/4 合理、0/4 联合代理命中; random_edit 2/4 合理、0/4 联合代理命中; full_resample 4/4 合理、1/4 联合代理命中。真实冻结 CPU 前向共 544 次。
- 不确定度。四目标先导；未作确认性 CI
- 历史重叠。P166 N18 与 P173 F02 分别是编辑及原生判定，不授予原创性
- 文献。Approximately Aligned Decoding；TreeCoder。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[native_repair.py](../src/native_repair.py) · [repair_eval_retry.py](../src/repair_eval_retry.py)。
- 原始结果。[pilot.csv](pilot.csv) · [repair_attempts.csv](repair_attempts.csv)。

12 次真实请求、CIF、失败和代理见 [重试归档](endpoint_repair_retry/discovery/)；初次缺 task 字段，原失败保留在 [初次归档](endpoint_repair/discovery/)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
