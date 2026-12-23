# 第十三轮50项　保守触发同起点声明置换

以第十二轮开发组实际运行的两臂端点进行留组回放。十种首动作可见信号各配五种阈值。在激活时使用已实测的完整置换臂，否则使用原六臂。候选和 E3/D4 收据对应同一组成和随机带。不同组成的 GPU、B3 和 D4 之间存在重叠，未拼接单组成耗时。

| 编号 | 信号／门限 | 留组合理／唯一／联合 | 全开发合理／唯一／联合 | 留组触发 |
| --- | --- | ---: | ---: | ---: |
| T01 | `typed_coverage／upper_quartile` | 64／59／40 | 64／59／40 | 5 |
| T02 | `typed_coverage／upper_half` | 64／60／39 | 64／59／38 | 11 |
| T03 | `typed_coverage／upper_two_thirds` | 63／59／38 | 63／60／39 | 12 |
| T04 | `typed_coverage／middle_half` | 63／56／38 | 63／57／39 | 7 |
| T05 | `typed_coverage／sparse_positive` | 64／59／40 | 64／59／39 | 7 |
| T06 | `physical_coverage／upper_quartile` | 64／60／41 | 64／60／41 | 7 |
| T07 | `physical_coverage／upper_half` | 64／60／40 | 64／60／40 | 10 |
| T08 | `physical_coverage／upper_two_thirds` | 64／61／40 | 64／61／40 | 14 |
| T09 | `physical_coverage／middle_half` | 64／57／39 | 64／57／39 | 7 |
| T10 | `physical_coverage／sparse_positive` | 64／60／41 | 64／60／41 | 7 |
| T11 | `typed_pair_gain／upper_quartile` | 64／59／40 | 64／60／41 | 4 |
| T12 | `typed_pair_gain／upper_half` | 64／61／41 | 64／61／41 | 11 |
| T13 | `typed_pair_gain／upper_two_thirds` | 63／60／39 | 64／61／41 | 14 |
| T14 | `typed_pair_gain／middle_half` | 63／57／39 | 64／57／40 | 10 |
| T15 | `typed_pair_gain／sparse_positive` | 64／60／40 | 64／60／40 | 7 |
| T16 | `physical_pair_gain／upper_quartile` | 64／60／41 | 64／59／41 | 6 |
| T17 | `physical_pair_gain／upper_half` | 64／60／40 | 64／60／39 | 9 |
| T18 | `physical_pair_gain／upper_two_thirds` | 64／61／40 | 64／61／40 | 13 |
| T19 | `physical_pair_gain／middle_half` | 64／57／39 | 64／58／39 | 7 |
| T20 | `physical_pair_gain／sparse_positive` | 64／60／40 | 64／60／41 | 8 |
| T21 | `typed_js／upper_quartile` | 64／60／41 | 64／60／41 | 5 |
| T22 | `typed_js／upper_half` | 64／60／39 | 64／60／40 | 11 |
| T23 | `typed_js／upper_two_thirds` | 64／61／40 | 64／60／39 | 14 |
| T24 | `typed_js／middle_half` | 64／57／39 | 64／56／38 | 9 |
| T25 | `typed_js／sparse_positive` | 64／60／40 | 64／60／40 | 7 |
| T26 | `physical_js／upper_quartile` | 64／60／41 | 64／60／41 | 5 |
| T27 | `physical_js／upper_half` | 64／60／41 | 64／60／40 | 9 |
| T28 | `physical_js／upper_two_thirds` | 64／60／39 | 64／60／39 | 13 |
| T29 | `physical_js／middle_half` | 64／56／38 | 64／56／38 | 8 |
| T30 | `physical_js／sparse_positive` | 64／60／41 | 64／60／41 | 8 |
| T31 | `coverage_per_site／upper_quartile` | 64／59／39 | 64／58／38 | 5 |
| T32 | `coverage_per_site／upper_half` | 64／60／39 | 64／60／39 | 11 |
| T33 | `coverage_per_site／upper_two_thirds` | 63／59／38 | 63／60／39 | 13 |
| T34 | `coverage_per_site／middle_half` | 63／56／39 | 63／58／41 | 8 |
| T35 | `coverage_per_site／sparse_positive` | 64／59／38 | 64／59／38 | 9 |
| T36 | `coverage_per_shifted／upper_quartile` | 64／59／40 | 64／59／40 | 5 |
| T37 | `coverage_per_shifted／upper_half` | 64／60／39 | 64／60／40 | 11 |
| T38 | `coverage_per_shifted／upper_two_thirds` | 63／60／39 | 63／60／39 | 13 |
| T39 | `coverage_per_shifted／middle_half` | 63／57／39 | 63／57／39 | 8 |
| T40 | `coverage_per_shifted／sparse_positive` | 64／59／40 | 64／59／39 | 7 |
| T41 | `coverage_to_collision／upper_quartile` | 64／59／40 | 64／59／40 | 6 |
| T42 | `coverage_to_collision／upper_half` | 64／59／38 | 64／59／38 | 10 |
| T43 | `coverage_to_collision／upper_two_thirds` | 63／59／37 | 63／59／37 | 13 |
| T44 | `coverage_to_collision／middle_half` | 63／56／37 | 63／56／37 | 7 |
| T45 | `coverage_to_collision／sparse_positive` | 64／59／40 | 64／59／39 | 7 |
| T46 | `coverage_without_loop_change／upper_quartile` | 64／59／40 | 64／59／40 | 5 |
| T47 | `coverage_without_loop_change／upper_half` | 64／60／39 | 64／59／38 | 11 |
| T48 | `coverage_without_loop_change／upper_two_thirds` | 63／59／38 | 63／60／39 | 12 |
| T49 | `coverage_without_loop_change／middle_half` | 63／56／38 | 63／57／39 | 7 |
| T50 | `coverage_without_loop_change／sparse_positive` | 64／59／40 | 64／59／39 | 7 |

19 条规则在留组和全开发记录同时达到数量和质量筛查。锁定元素对与自环类别碰撞期望减少的中位门限，两个回放均得合理 64、唯一 61、联合 41，原六对应为 64、56、40。第十三轮部署规则只使用生成前可计算的概率分布。 [50项逐组成数据和归因](../raw/screen.json) · [锁定规则](../config/rule.json)
