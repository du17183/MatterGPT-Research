# 资源台账

compute-1 实际 CPU 执行，总计 96 次完整 P96（60 条审计加 36 次强基线重放）。GPU **0 GPU·h**。已计量 user+system 共 0.244 CPU·h，表内包含失败加载与候选测试。并行 wall 按各阶段输出保留。GPU forward/backward、Hz、SM、访存和 Nsight 数据未取得。CPU 峰值记录为进程高水位，无单方法产线内存实测时明确标缺。

| 阶段 | wall | CPU user s | CPU sys s | 峰值 KiB | 退出 |
|---|---:|---:|---:|---:|---:|
| force_smoke | 0:21.54 | 9.93 | 1.36 | 1208872 | 1 |
| introspect358 | 0:26.37 | 9.89 | 1.49 | 1199724 | 1 |
| introspect358_archive | 0:15.02 | 9.37 | 1.17 | 1261720 | 0 |
| introspect358_retry | 0:15.58 | 8.78 | 1.28 | 1209804 | 1 |
| k11_diagnostic | 0:35.61 | 28.02 | 2.19 | 1373272 | 0 |
| k11_frozen | 0:35.56 | 26.47 | 1.98 | 1213700 | 0 |
| model_pilot | 0:33.17 | 21.69 | 1.8 | 1293616 | 0 |
| model_pilot_corrected | 0:28.57 | 21.91 | 1.7 | 1325748 | 0 |
| native_p96 | 2:08.99 | 431.92 | 20.69 | 1206664 | 0 |
| package362 | 0:00.76 | 0.15 | 0.03 | 38436 | 0 |
| package362_byte_checked | 0:00.59 | 0.13 | 0.01 | 38260 | 0 |
| profile_compute | 0:15.19 | 9.05 | 1.38 | 1210756 | 1 |
| profile_compute_archive | 0:29.43 | 24.15 | 1.99 | 1347052 | 0 |
| report358 | 0:00.42 | 0.16 | 0.01 | 41344 | 0 |
| report358_byte_checked | 0:00.41 | 0.14 | 0.01 | 41648 | 0 |
| report358_final | 0:00.44 | 0.17 | 0.03 | 41536 | 0 |
| report360 | 0:03.60 | 0.25 | 0.05 | 33068 | 0 |
| report361 | 0:01.31 | 0.71 | 0.1 | 85012 | 0 |
| strict_bytes | 0:47.15 | 18.08 | 2.25 | 1316968 | 0 |
| strict_bytes_detail | 0:28.18 | 9.96 | 1.23 | 1270168 | 0 |
| strong_reference361 | 1:12.70 | 155.34 | 6.29 | 1116820 | 0 |
| student_eq | 0:17.82 | 11.59 | 1.31 | 1267192 | 0 |
| surrogate_pilot | 0:20.90 | 13.31 | 1.7 | 1276360 | 0 |
| tp_pilot | 0:32.79 | 14.99 | 1.71 | 1301208 | 0 |

保留初版切分探针无法直接访问 freeze 消除的子模块，以及最初手写通道对照漏掉 layer1 的 self connection 的日志和 CSV。实际科学数据使用保留同一权重的修正代码；K11 专门比较真实 loader 已 freeze 与直接加载相同归档。 [环境探针](../logs/gpu_visibility.log) · [阶段原始计时](../P358_nequip_source_and_runtime_audit/P358_Stage_Timing.csv)
