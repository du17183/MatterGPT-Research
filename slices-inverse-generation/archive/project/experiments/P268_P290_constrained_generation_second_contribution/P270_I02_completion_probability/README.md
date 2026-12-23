# I02 完成概率引导

**STOP**。固定 MC8 增量劣于局部 C2。更长尾的通用方法仍需新假设。

- 机制。固定两级终端事件的 h(s)，以 frozen raw EOS 概率估计下一动作完成率
- 对照。原局部 C2、精确 oracle、8 次 Monte Carlo
- 结果。12 个真实两步尾；局部 C2 与 MC8 对精确有限尾的平均 TV 分别 0.1747、0.3794。
- 不确定度。未报告
- 历史重叠。P166 N13；P247 PFGP 区分未来结构数量
- 文献。Grammar-Aligned Decoding；P-GCD。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[generation_pilots.py](../src/generation_pilots.py)。
- 原始结果。[exact_tail_predictions.json](exact_tail_predictions.json) · [pilot.csv](pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
