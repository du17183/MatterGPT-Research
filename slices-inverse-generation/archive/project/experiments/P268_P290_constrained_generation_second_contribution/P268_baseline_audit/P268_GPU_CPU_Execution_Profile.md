# 冻结运行链分项计时


历史计量（240 请求 × 3 次）中 B0 静态与 B2 连续批的生成耗时中位为 25.705 和 20.739 s；计入公共 P96 和查重后，合理唯一吞吐 89.846→93.316 CIF/min（+3.86%）。历史 B3 更慢。GPU 同步与单 kernel 时序没有可独立拆分的双臂数据。[P108_B2_performance_baseline.md](../../P108_b2_grouped_prefix_drift/reports/P108_B2_performance_baseline.md)。

本次 CPU 固定前缀重放 12 个目标、830 次模型 batch forward、2,260 个有效行位置。模型 1.851069 s；约束 mask 0.022605 s；应用 mask + softmax 0.147174 s；状态更新 0.013987 s。含首轮框架开销，原始计时逐位置保存。GPU KV/活跃行性能由历史账本给出。本轮运行不包含真实 GPU 前向、CUDA transfer、CUDA sync 或新 GPU 端到端测量。[CPU 逐层记录](P268_CPU_Layer_Profile.csv)。

12 个已完成的四槽 D4 决策共 0.273736 ms。在线生成、重建、性质代理、去重不得与这一微基准直接相加。原 P96 整项、ALIGNN/P0 整项与 B1 增量在 [成本表](P268_Generation_Cost_Baseline.csv) 分列。
