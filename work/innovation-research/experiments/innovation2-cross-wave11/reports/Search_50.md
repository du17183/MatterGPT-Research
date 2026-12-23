# 第十一轮50项　保护原提议的置换判定

对已生成的周期图计算十种多重集 Jaccard 差异，交叉五个边际距离阈值。只有相同的三条请求按同一顺序曾被实际重构并交付时，才能查表得到冻结 D4 的结果。缺少联合端点记录的目标标记 UNKNOWN。假设 UNKNOWN 全满额时可得到数学上的宽松上界，未用于放行正式组。

| 编号 | 差异／边际 | 组合有实测 | 发生替换 | 已知净增 | 乐观净增上界 | 旧B组交付 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| R01 | `indexed_support／0.00` | 8/24 | 12 | +0 | +6 | 3 |
| R02 | `indexed_support／0.05` | 11/24 | 9 | +0 | +5 | 3 |
| R03 | `indexed_support／0.10` | 13/24 | 7 | +0 | +5 | 3 |
| R04 | `indexed_support／0.20` | 17/24 | 3 | +0 | +5 | 3 |
| R05 | `indexed_support／0.30` | 20/24 | 0 | +0 | +2 | 3 |
| R06 | `indexed_multiset／0.00` | 8/24 | 12 | +0 | +6 | 3 |
| R07 | `indexed_multiset／0.05` | 11/24 | 9 | +0 | +5 | 3 |
| R08 | `indexed_multiset／0.10` | 13/24 | 7 | +0 | +5 | 3 |
| R09 | `indexed_multiset／0.20` | 17/24 | 3 | +0 | +5 | 3 |
| R10 | `indexed_multiset／0.30` | 20/24 | 0 | +0 | +2 | 3 |
| R11 | `element_multiset／0.00` | 10/24 | 10 | +0 | +7 | 3 |
| R12 | `element_multiset／0.05` | 10/24 | 10 | +0 | +7 | 3 |
| R13 | `element_multiset／0.10` | 11/24 | 9 | +0 | +7 | 3 |
| R14 | `element_multiset／0.20` | 11/24 | 9 | +0 | +7 | 3 |
| R15 | `element_multiset／0.30` | 16/24 | 4 | +0 | +3 | 3 |
| R16 | `degree_multiset／0.00` | 12/24 | 8 | +0 | +3 | 3 |
| R17 | `degree_multiset／0.05` | 12/24 | 8 | +0 | +3 | 3 |
| R18 | `degree_multiset／0.10` | 13/24 | 7 | +0 | +3 | 3 |
| R19 | `degree_multiset／0.20` | 14/24 | 6 | +0 | +3 | 3 |
| R20 | `degree_multiset／0.30` | 17/24 | 3 | +0 | +2 | 3 |
| R21 | `degree_element／0.00` | 10/24 | 10 | +0 | +6 | 3 |
| R22 | `degree_element／0.05` | 10/24 | 10 | +0 | +6 | 3 |
| R23 | `degree_element／0.10` | 13/24 | 7 | +0 | +6 | 3 |
| R24 | `degree_element／0.20` | 13/24 | 7 | +0 | +6 | 3 |
| R25 | `degree_element／0.30` | 13/24 | 7 | +0 | +6 | 3 |
| R26 | `voltage_class／0.00` | 12/24 | 8 | +0 | +3 | 3 |
| R27 | `voltage_class／0.05` | 13/24 | 7 | +0 | +3 | 3 |
| R28 | `voltage_class／0.10` | 16/24 | 4 | +0 | +3 | 3 |
| R29 | `voltage_class／0.20` | 18/24 | 2 | +0 | +3 | 3 |
| R30 | `voltage_class／0.30` | 20/24 | 0 | +0 | +2 | 3 |
| R31 | `element_voltage／0.00` | 11/24 | 9 | +0 | +5 | 3 |
| R32 | `element_voltage／0.05` | 12/24 | 8 | +0 | +5 | 3 |
| R33 | `element_voltage／0.10` | 12/24 | 8 | +0 | +5 | 3 |
| R34 | `element_voltage／0.20` | 14/24 | 6 | +0 | +5 | 3 |
| R35 | `element_voltage／0.30` | 15/24 | 5 | +0 | +5 | 3 |
| R36 | `edge_endpoint／0.00` | 8/24 | 12 | +0 | +7 | 3 |
| R37 | `edge_endpoint／0.05` | 9/24 | 11 | +0 | +7 | 3 |
| R38 | `edge_endpoint／0.10` | 10/24 | 10 | +0 | +7 | 3 |
| R39 | `edge_endpoint／0.20` | 11/24 | 9 | +0 | +7 | 3 |
| R40 | `edge_endpoint／0.30` | 18/24 | 2 | +0 | +3 | 3 |
| R41 | `loops_voltage／0.00` | 12/24 | 8 | +0 | +3 | 3 |
| R42 | `loops_voltage／0.05` | 13/24 | 7 | +0 | +3 | 3 |
| R43 | `loops_voltage／0.10` | 16/24 | 4 | +0 | +3 | 3 |
| R44 | `loops_voltage／0.20` | 18/24 | 2 | +0 | +3 | 3 |
| R45 | `loops_voltage／0.30` | 20/24 | 0 | +0 | +2 | 3 |
| R46 | `endpoint_element／0.00` | 10/24 | 10 | +0 | +7 | 3 |
| R47 | `endpoint_element／0.05` | 10/24 | 10 | +0 | +7 | 3 |
| R48 | `endpoint_element／0.10` | 11/24 | 9 | +0 | +7 | 3 |
| R49 | `endpoint_element／0.20` | 11/24 | 9 | +0 | +7 | 3 |
| R50 | `endpoint_element／0.30` | 16/24 | 4 | +0 | +3 | 3 |

选择元素对边多重集，采用仍有相同乐观上界和已记录 B 保留的保守 0.20 边际。旧 B 的已重构三条原始请求和顺序完全保留。此规则在 24 个旧组成中有 13 个混合三元组没有实际端点，其真正贡献只能由新运行确定。 [50项原始数据](../raw/screen.json) · [锁定规则](../config/rule.json)
