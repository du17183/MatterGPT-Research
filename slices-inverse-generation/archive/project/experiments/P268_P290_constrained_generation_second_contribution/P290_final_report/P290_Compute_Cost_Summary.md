# 实际计算与资源

批准的上限 24 GPU·h，本轮消耗 0，训练次数为 0。两台 H20 都未找到独占卡。资源快照为只读查询。CPU 作业的累计墙钟分段求和 449.92 s；该数包含重叠和失败尝试，整轮实际历时另计。峰值为各进程报告值，工作集实际共享量未测。CPU 与 GPU 成本不得相互替代。

I04 新 CPU 生成 544 次前向、12 条请求；11 次 P96、4 个工作进程，单项墙钟 27.80 秒含 16.03 秒热身。9 份 CIF 单独做 P0（14.32 秒）和 ALIGNN（65.39 秒）。初次重建管线因缺 task 字段停止；只补同一批输入的元数据后修复并留痕，未重复生成。输出完整列表和替代实验限于冻结模型和 CPU。
[repair_attempts.csv](../P272_I04_counterexample_backtracking/repair_attempts.csv) · [geometry_repair.log](../logs/geometry_repair.log)。



| 阶段 | 墙钟 s | CPU 用户 s | CPU 系统 s | 峰值 RSS MiB | 退出码 | GPU·h | 记录 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| alignn_repair_retry | 88.16 | 31.24 | 4.75 | 520.4 | 0 | 0 | [alignn_repair_retry.resources.txt](../logs/alignn_repair_retry.resources.txt) |
| c2_wire_fixtures | 8.03 | 5.14 | 0.61 | 851.3 | 0 | 0 | [c2_wire_fixtures.resources.txt](../logs/c2_wire_fixtures.resources.txt) |
| cuda_wire_compile | 0.54 | 0.39 | 0.06 | 67.2 | 0 | 0 | [cuda_wire_compile.resources.txt](../logs/cuda_wire_compile.resources.txt) |
| geometry_repair | 114.27 | 38.49 | 7.81 | 1073.2 | 1 | 0 | [geometry_repair.resources.txt](../logs/geometry_repair.resources.txt) |
| geometry_repair_retry | 31.27 | 53.57 | 6.86 | 1090.3 | 0 | 0 | [geometry_repair_retry.resources.txt](../logs/geometry_repair_retry.resources.txt) |
| metrics_repair_retry | 10.14 | 4.65 | 0.72 | 868.7 | 0 | 0 | [metrics_repair_retry.resources.txt](../logs/metrics_repair_retry.resources.txt) |
| p0_repair_retry | 17.3 | 50.04 | 7.38 | 990.1 | 0 | 0 | [p0_repair_retry.resources.txt](../logs/p0_repair_retry.resources.txt) |
| p268_baseline | 104.86 | 23.71 | 1.62 | 1138.6 | 0 | 0 | [p268_baseline.resources.txt](../logs/p268_baseline.resources.txt) |
| p269_p274 | 24.62 | 23.28 | 0.79 | 917.5 | 0 | 0 | [p269_p274.resources.txt](../logs/p269_p274.resources.txt) |
| p275_p284 | 12.63 | 10.56 | 0.97 | 968.3 | 0 | 0 | [p275_p284.resources.txt](../logs/p275_p284.resources.txt) |
| p285_p288 | 11.27 | 9.09 | 0.78 | 859.3 | 0 | 0 | [p285_p288.resources.txt](../logs/p285_p288.resources.txt) |
| p289_cpu | 9.25 | 5.98 | 0.84 | 850.9 | 0 | 0 | [p289_cpu.resources.txt](../logs/p289_cpu.resources.txt) |
| p289_strong | 8.0 | 5.60 | 0.70 | 858.7 | 0 | 0 | [p289_strong.resources.txt](../logs/p289_strong.resources.txt) |
| repair_generate | 9.58 | 9.88 | 0.79 | 942.8 | 0 | 0 | [repair_generate.resources.txt](../logs/repair_generate.resources.txt) |
