# I15 资源感知准入

**STOP**。预声明准入机制未赢 FIFO 槽。显存为代理，未对生产排队作结论。

- 机制。基于到达队列等待与预测成本，在显存代理上做延期，保留所有请求
- 对照。FIFO 槽、固定 memory cap、普通 SLO
- 结果。92 条 CPU 服务记录及模拟到达，延迟 P95（ms）：balanced_memory 2.593、fifo_memory 2.533、fifo_slots 1.841。
- 不确定度。未报告
- 历史重叠。P107 FIFO/B2，P173 T03
- 文献。Orca；DistServe。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[infra_pilots.py](../src/infra_pilots.py)。
- 原始结果。[pilot.csv](pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
