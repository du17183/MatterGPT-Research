# I03 约束偏差校正

**INCONCLUSIVE**。有概率诊断，机制接近已有 SMC。缺等预算的新生成质量。

- 机制。对局部 C2 proposal 施加严格两个 token 的必要性比率并测 ESS/CIF 边界
- 对照。局部 C2、oracle、普通重要采样
- 结果。两步普通重要采样 64 粒子 TV 0.1087，ESS 54.18/64。
- 不确定度。未报告
- 历史重叠。P170 S01；P153 N03
- 文献。P-GCD；ASAp；TreeCoder。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[generation_pilots.py](../src/generation_pilots.py)。
- 原始结果。[pilot.csv](../P270_I02_completion_probability/pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
