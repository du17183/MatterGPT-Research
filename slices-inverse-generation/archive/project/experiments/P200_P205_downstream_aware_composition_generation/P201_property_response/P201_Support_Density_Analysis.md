# P201 条件支持密度

【已直接核查】在 19,508 条冻结训练标签的二维标准化空间中计数，无配方输入。半径 0.25，记录最近 64 距离。超出训练属性极值或 64 阶距离大于 1.0 归为外推，半径内少于 8 归低支持，少于 32 或超出 P1–P99 归边界，其余归插值。这是统计覆盖，真实热力学可实现性尚未验证。下表所有组每个 12 目标。无目标混合逐条来自训练标签。

| 队列 | 条件 | 插值 | 边界 | 低支持 | 外推 |
|---|---|---:|---:|---:|---:|
| Validation | correct | 10 | 2 | 0 | 0 |
| Validation | energy | 11 | 1 | 0 | 0 |
| Validation | gap | 10 | 2 | 0 | 0 |
| Validation | joint | 12 | 0 | 0 | 0 |
| Validation | rng_only | 10 | 2 | 0 | 0 |
| Validation | shuffle | 10 | 2 | 0 | 0 |
| Validation | mean | 12 | 0 | 0 | 0 |
| Calibration | correct | 12 | 0 | 0 | 0 |
| Calibration | energy | 12 | 0 | 0 | 0 |
| Calibration | gap | 12 | 0 | 0 | 0 |
| Calibration | joint | 12 | 0 | 0 | 0 |
| Calibration | rng_only | 12 | 0 | 0 | 0 |
| Calibration | shuffle | 12 | 0 | 0 | 0 |
| Calibration | mean | 12 | 0 | 0 | 0 |

[逐目标密度](P201_Support_Density.csv)
