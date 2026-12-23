# 实测计时和成本

| 实际对照 | 结构数 | P50 µs | P95 µs | 失败观察数 |
| --- | --- | --- | --- | --- |
| periodic_edges | 1 | 46850.806 | 46850.806 |  |
| periodic_edges | 1 | 10075.284 | 10075.284 |  |
| periodic_edges | 1 | 19989.237 | 19989.237 |  |
| periodic_edges | 1 | 6199.444 | 6199.444 |  |
| periodic_edges | 1 | 8697.246 | 8697.246 |  |
| periodic_edges | 1 | 7196.014 | 7196.014 |  |

GPU·h 0。同模组多个方向共享进程，方向级总 CPU 不能从模块时间切片相加。循环观测不是独立结构。微基准计时不代表 P96 全路径。

[模块资源收据](../P337_final_report/P337_Compute_Cost_Summary.md)
