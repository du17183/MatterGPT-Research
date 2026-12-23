# P210 资源账本

实际持卡 **0.02455 GPU·h**，compute-1 物理 1、5，已复查释放占用。P206 补样和 P208 共计入 P208 上限 1 GPU·h，P207 使用 CPU。第一次 P208 beta 配置序列化 NumPy 布尔值失败，未进入实际拓扑生成。修正 JSON 类型并保留失败日志后运行，失败持卡也计入。没有重新借用历史 GPU 作业。

| 租约 | UUID | 持卡秒 | 状态 |
|---|---|---:|---|
| P206_supplement.host.log | GPU-REDACTED | 52.22 | completed |
| P208_discovery.host.log | GPU-REDACTED | 6.02 | serialized-beta preparation failed before topology |
| P208_discovery_retry.host.log | GPU-REDACTED | 30.13 | completed |

| CPU 阶段 | 逻辑请求 | 不同 P96 作业 | 墙钟秒 | worker 合计秒 | P0/ALIGNN 秒 |
|---|---:|---:|---:|---:|---:|
| p206_supplement | 512 | 496 | 164.9 | 1140.1 | 49.7 / 33.5 |
| p208_guidance | 1024 | 244 | 206.7 | 851.1 | 25.6 / 9.5 |

预测模型训练两轮 CPU 分别 26.4、52.0 秒，含两种初始化、八个网络/目标组合和评估。已记录设备发放、辅助价值调用、物理前向和组成日志。候选共享时 GPU 执行成本计一次，实际部署各政策按选中请求承担其作业成本。同秒预算结果是实测组件费用的顺序重放。

[租约](P210_GPU_Lease_Ledger.csv) · [每臂成本](P208_Actual_Aggregate_Costs.csv)
