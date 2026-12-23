# I18 结构边界差分 Fuzz

**STOP**。强固定模板能复现优势；192 次覆盖及真实生产故障未超过强基线。

- 机制。phase×剩余预算×覆盖×自镜像交叉随机选择并最小化反例
- 对照。等192次随机、相位模板、交叉模板、一般覆盖模板
- 结果。留出首 16 次较随机多发现 1.25 类注入故障；较交叉模板为 0.00。
- 不确定度。随机 [0.50, 2.125]；交叉模板 [−0.375, 0.375] 类
- 历史重叠。P173 F02、P30 mask 审核；故障注入与实际缺陷分离
- 文献。NEZHA；Pythia；Nautilus。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[reliability_pilots.py](../src/reliability_pilots.py) · [confirm.py](../src/confirm.py) · [strong_checks.py](../src/strong_checks.py)。
- 原始结果。[mutant_witnesses.json](mutant_witnesses.json) · [pilot.csv](pilot.csv)。

[P289 留出和最强对照](../P289_strong_baseline_confirmation/P289_GO_STOP_Decision.md)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
