# I11 CPU/GPU 自适应位置

**BUDGET_LIMITED**。只读 GPU 检查未发现可独占卡。

- 机制。按 transfer+launch+compute 返回最小，未知 crossover 回退至 CPU
- 对照。全 CPU、全 GPU、静态阈值、测量后联合成本
- 结果。CPU 相位计时已记录。GPU launch、传输、同步和交叉点均待测，冻结默认全 CPU。
- 不确定度。未报告
- 历史重叠。P173 T01/T03；本轮没有实机门
- 文献。Gram2Token；XGrammar。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[infra_pilots.py](../src/infra_pilots.py)。
- 原始结果。[pilot.csv](pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
