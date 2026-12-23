# 第九轮50项　首词元分布风险触发

每条规则在旧第4轮开发组成的冻结 checkpoint 上读取真实首动作概率。阈值按组成组留出计算。整臂回放只使用实测原六候选和实测后三槽置换的 D4 结果。旧面板为 56 份。

| 编号 | 在线信号 | 阈值规则 | 触发组成 | 已记录净增 CIF | B组保留 |
| --- | --- | --- | ---: | ---: | --- |
| P01 | `mode_mass` | `upper_quartile` | 8 | +1 | 是 |
| P02 | `mode_mass` | `upper_half` | 11 | +3 | 是 |
| P03 | `mode_mass` | `lower_quartile` | 7 | +0 | 是 |
| P04 | `mode_mass` | `lower_half` | 13 | -1 | 否 |
| P05 | `mode_mass` | `middle_half` | 9 | +1 | 否 |
| P06 | `normalized_entropy` | `upper_quartile` | 7 | -1 | 否 |
| P07 | `normalized_entropy` | `upper_half` | 13 | -1 | 否 |
| P08 | `normalized_entropy` | `lower_quartile` | 9 | +3 | 是 |
| P09 | `normalized_entropy` | `lower_half` | 11 | +3 | 是 |
| P10 | `normalized_entropy` | `middle_half` | 8 | +0 | 是 |
| P11 | `self_mass` | `upper_quartile` | 0 | +0 | 是 |
| P12 | `self_mass` | `upper_half` | 0 | +0 | 是 |
| P13 | `self_mass` | `lower_quartile` | 0 | +0 | 是 |
| P14 | `self_mass` | `lower_half` | 0 | +0 | 是 |
| P15 | `self_mass` | `middle_half` | 0 | +0 | 是 |
| P16 | `other_element_mass` | `upper_quartile` | 0 | +0 | 是 |
| P17 | `other_element_mass` | `upper_half` | 0 | +0 | 是 |
| P18 | `other_element_mass` | `lower_quartile` | 3 | +0 | 是 |
| P19 | `other_element_mass` | `lower_half` | 3 | +0 | 是 |
| P20 | `other_element_mass` | `middle_half` | 0 | +0 | 是 |
| P21 | `support_fraction` | `upper_quartile` | 8 | -1 | 否 |
| P22 | `support_fraction` | `upper_half` | 10 | -1 | 否 |
| P23 | `support_fraction` | `lower_quartile` | 4 | +3 | 是 |
| P24 | `support_fraction` | `lower_half` | 13 | +3 | 是 |
| P25 | `support_fraction` | `middle_half` | 3 | +0 | 是 |
| P26 | `typed_entropy` | `upper_quartile` | 8 | +0 | 是 |
| P27 | `typed_entropy` | `upper_half` | 10 | +0 | 是 |
| P28 | `typed_entropy` | `lower_quartile` | 2 | +0 | 是 |
| P29 | `typed_entropy` | `lower_half` | 8 | +1 | 是 |
| P30 | `typed_entropy` | `middle_half` | 2 | +0 | 是 |
| P31 | `typed_mode_mass` | `upper_quartile` | 8 | +2 | 是 |
| P32 | `typed_mode_mass` | `upper_half` | 10 | +1 | 否 |
| P33 | `typed_mode_mass` | `lower_quartile` | 8 | +0 | 是 |
| P34 | `typed_mode_mass` | `lower_half` | 12 | +0 | 是 |
| P35 | `typed_mode_mass` | `middle_half` | 8 | +0 | 否 |
| P36 | `sampled_endpoint_classes` | `upper_quartile` | 6 | +0 | 是 |
| P37 | `sampled_endpoint_classes` | `upper_half` | 11 | -1 | 否 |
| P38 | `sampled_endpoint_classes` | `lower_quartile` | 5 | +2 | 是 |
| P39 | `sampled_endpoint_classes` | `lower_half` | 12 | +3 | 是 |
| P40 | `sampled_endpoint_classes` | `middle_half` | 4 | +1 | 是 |
| P41 | `removed_top_p_mass` | `upper_quartile` | 6 | +2 | 是 |
| P42 | `removed_top_p_mass` | `upper_half` | 12 | +3 | 是 |
| P43 | `removed_top_p_mass` | `lower_quartile` | 8 | -1 | 否 |
| P44 | `removed_top_p_mass` | `lower_half` | 12 | -1 | 否 |
| P45 | `removed_top_p_mass` | `middle_half` | 10 | +1 | 是 |
| P46 | `top_gap` | `upper_quartile` | 8 | +2 | 是 |
| P47 | `top_gap` | `upper_half` | 12 | +2 | 是 |
| P48 | `top_gap` | `lower_quartile` | 7 | +0 | 是 |
| P49 | `top_gap` | `lower_half` | 12 | +0 | 否 |
| P50 | `top_gap` | `middle_half` | 9 | +0 | 否 |

用激活最少的最优规则锁定首词元 Top-p 支持比例小于 0.50。旧面板触发四个组成，保留 JVASP-79050，实测整臂记录由 56 增至 59。独立开发数据未参与阈值选择。 [逐组成首动作与50条规则](../raw/prefill.json) · [锁定规则](../config/rule.json)
