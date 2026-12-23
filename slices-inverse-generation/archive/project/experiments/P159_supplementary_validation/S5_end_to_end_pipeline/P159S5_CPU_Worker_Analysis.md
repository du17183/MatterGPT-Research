# CPU worker 与计算成本

同机端到端在首轮 P96 worker 120 s 初始化门槛处失败。后续只做统一双机恢复，compute-1 GPU 解码，compute-2 上同规格 16 worker 跑全部 CPU 评价。双机时钟含 SSH 与共享文件系统等待，孤立冷目录的含义是新候选、端点与评价缓存。原失败未计为性能重复。

[恢复合同](../manifests/s5_split_host_recovery.md)。

| 模式 | 模型 | 配对块 | 秒 | 合理唯一/分 | 合格唯一/分 |
| --- | --- | --- | --- | --- | --- |
| cold_independent_batch | BWC | 5 | 525.55 | 12.22 | 6.62 |
| cold_independent_batch | E1C | 5 | 519.00 | 12.49 | 6.82 |
| cold_independent_batch | E2 | 5 | 407.23 | 15.03 | 8.40 |
| hot_same_arm_exact_endpoints | BWC | 5 | 80.72 | 79.54 | 43.11 |
| hot_same_arm_exact_endpoints | E1C | 5 | 47.68 | 135.91 | 74.25 |
| hot_same_arm_exact_endpoints | E2 | 5 | 13.25 | 461.98 | 258.16 |

| 模式 | 对照 | N07 − 对照 合格唯一/分 | 相对变化 | 配对 95% CI（相对） |
| --- | --- | --- | --- | --- |
| cold_independent_batch | E1C | 1.58 | +23.13% | -2.33% 至 +53.15% |
| cold_independent_batch | BWC | 1.78 | +26.83% | -3.21% 至 +69.93% |
| hot_same_arm_exact_endpoints | E1C | 183.91 | +247.70% | +159.18% 至 +317.44% |
| hot_same_arm_exact_endpoints | BWC | 215.05 | +498.81% | +298.59% 至 +855.95% |

| 模型 | 重建墙钟/端到端 | 转码及模型墙钟/端到端 | CPU workers |
| --- | --- | --- | --- |
| BWC | 42.24% | 19.08% | ('16',) |
| E1C | 42.10% | 8.81% | ('16',) |
| E2 | 47.58% | 2.52% | ('16',) |

每个完整冷块 8 个开发条件、每条件 8 请求与 3 D4 槽，所有失败保留。计时从载入模型开始到批内 D4 结果。每臂独立冷目录。热分支仅复用该臂同一请求通过逐 Token、结束状态和 RNG tape SHA 判等的端点，再执行 D4 选择。各臂共享已认证运行环境和 16 个重建 CPU worker。生成及重建顺序执行，P0 与 ALIGNN 并行，其墙钟分段存在交叠。阶段秒数使用各自 receipt，队列和文件 I/O 无法完整分离。合格唯一指合理有效、形成能和带隙代理联中、P0 误差 ≤0.35 且存在指纹，先按每条件结构等价类计一次再合计。模型内质量与独立质量筛查使用不同组成组。五个块均用于主分析。逐一剔除任一单块的描述性敏感度另表保留，不参与裁决。[敏感度表](../S7_final_decision/Paired_Throughput_Leave_One_Block_Out.csv)。
