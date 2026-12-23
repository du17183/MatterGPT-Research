# I05 草稿引导

**INCONCLUSIVE**。真实重排证据限接口。未验证草稿接受率、端到端收益。

- 机制。保留图事件多重集，检查反向边、平行边和自镜像候选重序
- 对照。原 C2、同目标归档 Best-of-K、重序前 post-validator
- 结果。12 条真实图事件重排检查。保留多重边和周期自镜像语义，留出草稿模型训练和真实对照。
- 不确定度。未报告
- 历史重叠。P159 事件表示；P128–133 结构图探索
- 文献。DCCD。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[generation_pilots.py](../src/generation_pilots.py)。
- 原始结果。[pilot.csv](pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
