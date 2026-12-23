# P141 · 真实条件响应

12 份来自历史认证来源的固定组成/晶系序列。每个位置重新计算两个轴各取高低的 4 个条件和中心，按同一 C2 合法支持归一。每个固定位置在观测到相同完整前缀的条件下比较。形成能/带隙目标分别为匹配窗口内的 ±0.35 eV/atom 或 ±0.50 eV 截断。单一结构的全范围相邻条件未有独立可实现性认证，这组仅为机制干预。

| 干预 | 角色 | 目标簇 | 平均合法分布 TV |
| --- | --- | --- | --- |
| both | declaration | 12 | 0.158252 |
| both | edge_or_closure | 12 | 0.022743 |
| both | endpoint | 12 | 0.044479 |
| both | eos_position | 12 | 0.026576 |
| both | header | 12 | 0.071124 |
| both | periodic_image | 12 | 0.062762 |
| eform_axis | declaration | 12 | 0.147652 |
| eform_axis | edge_or_closure | 12 | 0.023398 |
| eform_axis | endpoint | 12 | 0.040831 |
| eform_axis | eos_position | 12 | 0.021417 |
| eform_axis | header | 12 | 0.046935 |
| eform_axis | periodic_image | 12 | 0.059736 |
| gap_axis | declaration | 12 | 0.070212 |
| gap_axis | edge_or_closure | 12 | 0.010313 |
| gap_axis | endpoint | 12 | 0.022828 |
| gap_axis | eos_position | 12 | 0.018842 |
| gap_axis | header | 12 | 0.052313 |
| gap_axis | periodic_image | 12 | 0.037580 |

真实自由生成用同一赋值 RNG，六臂各 96，请求包含失败。中心使用原始目标，LL/LH/HL/HH 的命中是相对其自身目标计算。C2 单条件系统只在中心运行，其帶隙参考未输入。

| 臂 | 分母 | 有效槽数（总） | 合理率 | 联合命中 | 形成能 MAE | 带隙 MAE |
| --- | --- | --- | --- | --- | --- | --- |
| CURRENT_C2 | RAW | 96 | 85.42% | 83.33% | 0.112 | 0.143 |
| DUAL_CENTER | RAW | 96 | 84.38% | 82.29% | 0.105 | 0.095 |
| HH | RAW | 96 | 88.54% | 38.54% | 0.290 | 0.410 |
| HL | RAW | 96 | 89.58% | 48.96% | 0.288 | 0.144 |
| LH | RAW | 96 | 93.75% | 48.96% | 0.223 | 0.390 |
| LL | RAW | 96 | 90.62% | 63.54% | 0.252 | 0.147 |
| CURRENT_C2 | D2 | 36 | 94.44% | 91.67% | 0.097 | 0.144 |
| DUAL_CENTER | D2 | 36 | 100.00% | 97.22% | 0.096 | 0.122 |
| HH | D2 | 36 | 100.00% | 47.22% | 0.283 | 0.396 |
| HL | D2 | 36 | 100.00% | 50.00% | 0.279 | 0.179 |
| LH | D2 | 36 | 100.00% | 44.44% | 0.195 | 0.393 |
| LL | D2 | 36 | 100.00% | 77.78% | 0.202 | 0.170 |
| CURRENT_C2 | D4 | 36 | 94.44% | 91.67% | 0.101 | 0.138 |
| DUAL_CENTER | D4 | 36 | 100.00% | 97.22% | 0.104 | 0.126 |
| HH | D4 | 36 | 100.00% | 41.67% | 0.284 | 0.410 |
| HL | D4 | 36 | 100.00% | 55.56% | 0.271 | 0.144 |
| LH | D4 | 36 | 100.00% | 47.22% | 0.193 | 0.388 |
| LL | D4 | 36 | 100.00% | 77.78% | 0.206 | 0.172 |

配对目标均值模型以高 − 低构成主效应，交互式为 HH−HL−LH+LL。连续属性只使用有限、可读端点，样本选择受到后端可重构性约束，置信区间以组成/目标配对 bootstrap。

| 阶段 | 干预→输出 | 目标组 | 均差 | 95% CI | 正向组 |
| --- | --- | --- | --- | --- | --- |
| RAW | E_axis_to_eform_mean | 12 | +0.0007 | [-0.0208, 0.0188] | 7 |
| RAW | Gap_axis_to_gap_mean | 12 | +0.0170 | [-0.0037, 0.0416] | 6 |
| RAW | E_axis_to_gap_mean | 12 | +0.0019 | [-0.0316, 0.0363] | 6 |
| RAW | Gap_axis_to_eform_mean | 12 | -0.0196 | [-0.0508, 0.01] | 4 |
| RAW | interaction_eform_mean | 12 | +0.0119 | [-0.032, 0.0652] | 6 |
| RAW | interaction_gap_mean | 12 | -0.0088 | [-0.0515, 0.0362] | 6 |
| D2 | E_axis_to_eform_mean | 12 | +0.0434 | [0.0242, 0.0627] | 10 |
| D2 | Gap_axis_to_gap_mean | 12 | +0.0103 | [-0.0287, 0.0426] | 7 |
| D2 | E_axis_to_gap_mean | 12 | +0.0068 | [-0.0433, 0.0537] | 8 |
| D2 | Gap_axis_to_eform_mean | 12 | -0.0037 | [-0.0233, 0.0139] | 6 |
| D2 | interaction_eform_mean | 12 | +0.0043 | [-0.0334, 0.0451] | 5 |
| D2 | interaction_gap_mean | 12 | -0.0059 | [-0.0746, 0.0487] | 8 |
| D4 | E_axis_to_eform_mean | 12 | +0.0427 | [0.0276, 0.0564] | 11 |
| D4 | Gap_axis_to_gap_mean | 12 | +0.0203 | [-0.0187, 0.0665] | 7 |
| D4 | E_axis_to_gap_mean | 12 | -0.0243 | [-0.0821, 0.0169] | 7 |
| D4 | Gap_axis_to_eform_mean | 12 | -0.0077 | [-0.0274, 0.0109] | 6 |
| D4 | interaction_eform_mean | 12 | -0.0058 | [-0.0398, 0.0264] | 6 |
| D4 | interaction_gap_mean | 12 | +0.0054 | [-0.0388, 0.0593] | 6 |

完整原始分布与端点 [条件角色](paired_dual_condition_logits.csv) · [串扰逐目标](factorial_free_response.csv) · [所有指标](../data/baseline_response/all_arm_summary.csv)。两项均为 proxy。
