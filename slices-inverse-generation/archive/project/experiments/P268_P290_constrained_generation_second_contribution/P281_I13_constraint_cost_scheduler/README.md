# I13 约束成本预测与队列

**INCONCLUSIVE**。已观测前缀可预测 CPU 成本；真实队列的 P95、吞吐、显存和等预算对照缺失。

- 机制。第24个已观测 token 的真实成本和图状态嵌入鲁棒回归用于成本预估
- 对照。全局中位数；真实 FIFO/SJF（完整排队未测）
- 结果。92 条 Discovery 请求；CPU 成本预测 MAE 0.277057→0.172411 ms。
- 不确定度。预测误差按目标配对区间见总表
- 历史重叠。P107 state signal；P173 T03 cost predictor
- 文献。Efficient LLM Scheduling by Learning to Rank；FastServe。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[infra_pilots.py](../src/infra_pilots.py)。
- 原始结果。[pilot.csv](pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
