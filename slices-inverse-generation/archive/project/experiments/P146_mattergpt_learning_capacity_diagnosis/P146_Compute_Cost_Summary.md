# 真实持卡成本与工程开销

【已直接核查】 本轮使用 compute-1 物理 GPU1 的单张 H20；compute-2 复核时各卡均有其他进程。每段持卡按首次租约前置资源核验后至释放计时，包含进程冷启动。外部 PID 一律不共享；CPU 重构和代理评价单列。

| 租约 | 主机 | 卡 | UUID | 持卡秒 | GPU·h | 外层返回 |
| --- | --- | --- | --- | --- | --- | --- |
| discovery | compute-1 | 1 | GPU-REDACTED | 361.95 | 0.100543 | 0 |
| inference | compute-1 | 1 | GPU-REDACTED | 379.00 | 0.105277 | 0 |
| long_diagnostic | compute-1 | 1 | GPU-REDACTED | 50.98 | 0.014161 | 0 |
| training | compute-1 | 1 | GPU-REDACTED | 502.19 | 0.139496 | 126 |

总持卡 **0.359478 GPU·h**，总上限 16。训练外层返回 126，原因是运行期间编辑了外层脚本后 bash 续读到了无可执行位的 runtime.sh，保留了错误。训练子进程资源账本 Exit status 0，完成标志和八臂 receipt 齐全，GPU 上下文已释放。未重训，下一阶段用这些已认证的权重。

- validation 原始 960 请求，实际重构 810 个去重作业，CPU 重构 221.8s。p0 67.7s, alignn 22.7s。
- response 原始 2880 请求，实际重构 1712 个去重作业，CPU 重构 198.8s。p0 68.5s, alignn 25.4s。
- discovery 原始 4096 请求，实际重构 3352 个去重作业，CPU 重构 800.5s。p0 196.3s, alignn 83.3s。
