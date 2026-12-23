# 计算成本

GPU 0 GPU·h。两台 H20 没有空闲卡。32/128 样本 EAML 小训练、匹配训练、真实自由生成、P96 重建、属性评估、GCO 真实梯度均在 CPU，未修改正式环境。日志保留失败与修复。多工序并行，逐程序墙钟不能直接相加当实耗。

| 工序 | CPU 实测 |
| --- | --- |
| P251 等价认证、评分与估计 | 100.57 s，4 Torch 线程 |
| P252 准备、健全性与 8 臂训练 | 98.05 s，4 线程 |
| 9 臂生成 | 68.77 s，12267 次批前向 |
| P96 重建 | 395.72 s，725 个去重作业，8 workers |
| P253 暖机与梯度诊断 | 77.55 s，4 线程，1,214,574 模型输入 Token |
| 独立确认与 P254 | NOT_RUN |

P96 失败与未准入状态均保存。{'UNIQUE_CIF': 833, 'REJECTED': 10, 'NUMERIC_FAILURE': 3, 'CELL_COLLAPSE': 5, 'PARAMETERIZED_FAMILY': 7, 'GEOMETRY_REJECTED': 6}。CPU 工序、退出码、RSS 各记。P252 按共同候选数，等训练 Token 与 padded-shape FLOPs 的 E1–E7 是主要控制。批调用与逐样本评分是不同物理计数。没有 GPU 时间收益或等端到端墙钟的确认性证据。

[资源台账](P255_Resource_Ledger.csv) · [GPU 资源快照](../logs/gpu_preflight.txt)
