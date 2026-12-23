# J20 跨阶段 Backpressure

**INCONCLUSIVE**。可降低队列峰值；真实串流、CPU/GPU idle 和逐请求 ALIGNN 缺数据，无实测端到端收益。

- 新决策。有界未完成重建队列阻塞生产者，保留全部请求。
- 主要对照。无界 FIFO、不同固定容量、异步共享池。
- 实测或档案回放。三组归档服务重放，容量 8 的相对耗时变化 0.00% [0.00%, 0.00%]，全部请求完成。
- 不确定度。回放模型区间，不能代替实机
- 历史重叠。P173 T01，P290 I15 不含跨阶段多池。
- 源码。[geometry_pilots.py](../src/geometry_pilots.py)。
- 原始产物。[pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
