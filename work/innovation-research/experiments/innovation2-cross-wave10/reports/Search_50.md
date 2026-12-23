# 第十轮50项　首边混合分布与单次预填

使用三个冻结 checkpoint 在旧开发的 24 个组成上，实际前向计算原声明和不同声明预填后的第一步端点分布。按十种分布覆盖、重复、自环及散度信号和五种触发门限做比较。只使用完整原臂或完整置换臂的历史 D4 证据。

| 编号 | 指标／门限 | 留组验证净增 | 留组验证触发 | 全旧开发净增 | 保住 B 组第 5 槽 |
| --- | --- | ---: | ---: | ---: | --- |
| C01 | `typed_coverage／positive` | +2 | 24 | +2 | 否 |
| C02 | `typed_coverage／upper_quartile` | +2 | 6 | +2 | 是 |
| C03 | `typed_coverage／upper_half` | +3 | 11 | +3 | 是 |
| C04 | `typed_coverage／lower_half` | -1 | 13 | -1 | 否 |
| C05 | `typed_coverage／middle_half` | +0 | 12 | +0 | 否 |
| C06 | `physical_coverage／positive` | +2 | 24 | +2 | 否 |
| C07 | `physical_coverage／upper_quartile` | +3 | 7 | +2 | 是 |
| C08 | `physical_coverage／upper_half` | +3 | 13 | +3 | 是 |
| C09 | `physical_coverage／lower_half` | -1 | 11 | -1 | 否 |
| C10 | `physical_coverage／middle_half` | +0 | 10 | +0 | 否 |
| C11 | `element_coverage／positive` | +2 | 24 | +2 | 否 |
| C12 | `element_coverage／upper_quartile` | +1 | 6 | +1 | 是 |
| C13 | `element_coverage／upper_half` | +2 | 11 | +3 | 是 |
| C14 | `element_coverage／lower_half` | +0 | 13 | -1 | 否 |
| C15 | `element_coverage／middle_half` | +2 | 12 | +2 | 是 |
| C16 | `loop_reduction／positive` | +0 | 0 | +0 | 是 |
| C17 | `loop_reduction／upper_quartile` | +0 | 0 | +0 | 是 |
| C18 | `loop_reduction／upper_half` | +0 | 0 | +0 | 是 |
| C19 | `loop_reduction／lower_half` | +0 | 0 | +0 | 是 |
| C20 | `loop_reduction／middle_half` | +0 | 0 | +0 | 是 |
| C21 | `typed_pair_gain／positive` | +2 | 24 | +2 | 否 |
| C22 | `typed_pair_gain／upper_quartile` | +2 | 7 | +2 | 是 |
| C23 | `typed_pair_gain／upper_half` | +3 | 12 | +2 | 否 |
| C24 | `typed_pair_gain／lower_half` | -1 | 12 | +0 | 否 |
| C25 | `typed_pair_gain／middle_half` | +0 | 8 | +0 | 否 |
| C26 | `physical_pair_gain／positive` | +2 | 24 | +2 | 否 |
| C27 | `physical_pair_gain／upper_quartile` | +2 | 8 | +2 | 是 |
| C28 | `physical_pair_gain／upper_half` | +3 | 11 | +3 | 是 |
| C29 | `physical_pair_gain／lower_half` | -1 | 13 | -1 | 否 |
| C30 | `physical_pair_gain／middle_half` | +1 | 8 | +0 | 否 |
| C31 | `element_pair_gain／positive` | +2 | 24 | +2 | 否 |
| C32 | `element_pair_gain／upper_quartile` | +3 | 9 | +1 | 是 |
| C33 | `element_pair_gain／upper_half` | +3 | 11 | +3 | 是 |
| C34 | `element_pair_gain／lower_half` | -1 | 13 | -1 | 否 |
| C35 | `element_pair_gain／middle_half` | -1 | 9 | +1 | 否 |
| C36 | `typed_js／positive` | +2 | 24 | +2 | 否 |
| C37 | `typed_js／upper_quartile` | +2 | 6 | +2 | 是 |
| C38 | `typed_js／upper_half` | +2 | 12 | +2 | 是 |
| C39 | `typed_js／lower_half` | +0 | 12 | +0 | 否 |
| C40 | `typed_js／middle_half` | +0 | 13 | +1 | 否 |
| C41 | `physical_js／positive` | +2 | 24 | +2 | 否 |
| C42 | `physical_js／upper_quartile` | +2 | 7 | +2 | 是 |
| C43 | `physical_js／upper_half` | +3 | 12 | +3 | 是 |
| C44 | `physical_js／lower_half` | -1 | 12 | -1 | 否 |
| C45 | `physical_js／middle_half` | +1 | 11 | +1 | 是 |
| C46 | `element_js／positive` | +2 | 24 | +2 | 否 |
| C47 | `element_js／upper_quartile` | +0 | 8 | +0 | 是 |
| C48 | `element_js／upper_half` | +1 | 12 | +1 | 是 |
| C49 | `element_js／lower_half` | +1 | 12 | +1 | 否 |
| C50 | `element_js／middle_half` | +3 | 10 | +3 | 是 |

冻结元素对／自环类别的预期覆盖增量，触发阈值用旧开发中位数。该规则留组与全旧开发均增加 3 份，并保留 B 组。多个规则并列时优先使用对原子索引不敏感且直接以期望类覆盖为目标的指标。 [实际分布与 50 项规则](../raw/screen.json) · [冻结规则](../config/rule.json)
