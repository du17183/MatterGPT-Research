# 第十四轮50项　同组成声明顺序的似然信号

在旧第十二轮开发组成上，以冻结模型对原声明和置换声明做逐 Token 前向。比较针对剩余元素多重集的相对似然和全词表可能性。十种在线可计算指标交叉五种阈值，按组成组保留真实已跑端点来筛查。配对合计只复用实际交付，不组合不同运行的时钟。

| 编号 | 信号／门限 | 留组合理／唯一／联合 | 全旧开发合理／唯一／联合 | 全部规则触发数 |
| --- | --- | ---: | ---: | ---: |
| L01 | `mean_margin／upper_third` | 63／56／38 | 63／56／38 | 7 |
| L02 | `mean_margin／upper_half` | 63／58／39 | 63／56／38 | 10 |
| L03 | `mean_margin／lower_half` | 64／58／39 | 64／60／40 | 10 |
| L04 | `mean_margin／lower_third` | 64／58／39 | 64／58／39 | 7 |
| L05 | `mean_margin／middle_third` | 64／58／41 | 64／58／41 | 6 |
| L06 | `worst_margin／upper_third` | 63／56／39 | 63／56／39 | 7 |
| L07 | `worst_margin／upper_half` | 63／58／39 | 63／56／38 | 10 |
| L08 | `worst_margin／lower_half` | 64／58／39 | 64／60／40 | 10 |
| L09 | `worst_margin／lower_third` | 64／57／38 | 64／58／39 | 7 |
| L10 | `worst_margin／middle_third` | 64／59／41 | 64／58／40 | 6 |
| L11 | `best_margin／upper_third` | 63／56／38 | 63／55／37 | 7 |
| L12 | `best_margin／upper_half` | 63／58／39 | 63／58／39 | 10 |
| L13 | `best_margin／lower_half` | 64／58／39 | 64／58／39 | 10 |
| L14 | `best_margin／lower_third` | 64／58／39 | 64／58／40 | 7 |
| L15 | `best_margin／middle_third` | 64／58／41 | 64／59／41 | 6 |
| L16 | `typical_margin／upper_third` | 64／57／40 | 63／56／39 | 7 |
| L17 | `typical_margin／upper_half` | 63／56／38 | 63／56／38 | 10 |
| L18 | `typical_margin／lower_half` | 64／60／40 | 64／60／40 | 10 |
| L19 | `typical_margin／lower_third` | 64／58／39 | 64／60／40 | 7 |
| L20 | `typical_margin／middle_third` | 63／57／39 | 64／56／39 | 6 |
| L21 | `margin_spread／upper_third` | 64／57／38 | 64／57／38 | 7 |
| L22 | `margin_spread／upper_half` | 64／57／37 | 64／57／37 | 10 |
| L23 | `margin_spread／lower_half` | 63／59／41 | 63／59／41 | 10 |
| L24 | `margin_spread／lower_third` | 63／57／40 | 63／57／40 | 7 |
| L25 | `margin_spread／middle_third` | 64／58／40 | 64／58／40 | 6 |
| L26 | `head_margin／upper_third` | 63／56／39 | 63／56／39 | 7 |
| L27 | `head_margin／upper_half` | 63／58／39 | 63／56／38 | 10 |
| L28 | `head_margin／lower_half` | 64／58／39 | 64／60／40 | 10 |
| L29 | `head_margin／lower_third` | 64／58／39 | 64／58／39 | 7 |
| L30 | `head_margin／middle_third` | 64／58／40 | 64／58／40 | 6 |
| L31 | `tail_margin／upper_third` | 63／55／38 | 63／55／38 | 7 |
| L32 | `tail_margin／upper_half` | 63／56／39 | 63／57／40 | 10 |
| L33 | `tail_margin／lower_half` | 64／60／39 | 64／59／38 | 10 |
| L34 | `tail_margin／lower_third` | 64／59／41 | 64／59／40 | 7 |
| L35 | `tail_margin／middle_third` | 64／58／39 | 64／58／40 | 6 |
| L36 | `worst_atom_margin／upper_third` | 64／58／40 | 64／57／40 | 7 |
| L37 | `worst_atom_margin／upper_half` | 64／60／41 | 63／57／39 | 10 |
| L38 | `worst_atom_margin／lower_half` | 63／56／37 | 64／59／39 | 10 |
| L39 | `worst_atom_margin／lower_third` | 63／56／37 | 64／57／39 | 7 |
| L40 | `worst_atom_margin／middle_third` | 64／58／41 | 63／58／39 | 6 |
| L41 | `worst_full_logp／upper_third` | 63／56／38 | 63／56／39 | 7 |
| L42 | `worst_full_logp／upper_half` | 63／56／38 | 63／56／38 | 10 |
| L43 | `worst_full_logp／lower_half` | 64／60／40 | 64／60／40 | 10 |
| L44 | `worst_full_logp／lower_third` | 64／59／40 | 64／59／40 | 7 |
| L45 | `worst_full_logp／middle_third` | 64／57／40 | 64／57／39 | 6 |
| L46 | `full_logp_gain／upper_third` | 63／56／39 | 63／56／39 | 7 |
| L47 | `full_logp_gain／upper_half` | 63／56／38 | 63／56／38 | 10 |
| L48 | `full_logp_gain／lower_half` | 64／60／40 | 64／60／40 | 10 |
| L49 | `full_logp_gain／lower_third` | 64／59／40 | 64／60／41 | 7 |
| L50 | `full_logp_gain／middle_third` | 64／57／39 | 64／56／38 | 6 |

在留组和全旧开发均有 60 份唯一交付、64 份合理和 40 份联合命中的规则中，选择实现只需一次现有 logits 归约的全词表似然增益。范围是旧开发组成。迁移和冷启动耗时由新组成测量。 [50项原始数据](../raw/screen.json) · [锁定规则](../config/rule.json)
