# 计算资源与释放凭证

实际总持卡 **1.3882 GPU·h**，上限 16 GPU·h。CPU 资源由每进程 GNU time 和重建、代理、指标 receipt 另记。各段 after 为空表示检查时该 UUID 已无计算进程。

| 作业 | 任务 | 主机 | 卡 | 实测秒 | GPU·h | 退出码 | 释放后运行进程 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| benchmark_end_to_end | S5 | compute-1 | 1 | 197.85 | 0.0550 | 1 | 0 |
| benchmark_end_to_end_split | S5 | compute-1 | 1 | 1607.79 | 0.4466 | 0 | 0 |
| benchmark_h20 | S4 | compute-1 | 1 | 536.79 | 0.1491 | 0 | 0 |
| benchmark_support_cache | S4 | compute-1 | 1 | 185.92 | 0.0516 | 0 | 0 |
| generate_dev | S6 | compute-1 | 1 | 32.62 | 0.0091 | 0 | 0 |
| generate_screen | S6 | compute-1 | 1 | 1120.82 | 0.3113 | 0 | 0 |
| microprofile_train | S4 | compute-1 | 1 | 25.56 | 0.0071 | 0 | 0 |
| train_equal | S1 | compute-1 | 1 | 406.76 | 0.1130 | 0 | 0 |
| train_fields | S3 | compute-1 | 1 | 746.39 | 0.2073 | 0 | 0 |
| train_wide | S2 | compute-1 | 1 | 137.10 | 0.0381 | 0 | 0 |

CPU 派发失败记录 {}。性能和质量分离，热路径仅复用同一臂自身端点。台账包含通过及失败的已持卡作业。
