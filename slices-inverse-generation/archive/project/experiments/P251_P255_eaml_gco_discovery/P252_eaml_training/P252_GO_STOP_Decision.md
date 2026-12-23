# P252 STOP 当前 EAML

| E3 的对照 | 合理唯一差 | 配对 95% CI | 胜/和/负 | 联合代理差 | Holm p |
|---|---|---|---|---|---|
| B1 | +1.04 pp | [-5.21, +9.38] pp | [2, 7, 3] | +7.29 pp | 未核查 |
| E0 | -1.04 pp | [-4.17, +2.08] pp | [1, 9, 2] | +2.08 pp | 未核查 |
| E1 | +1.04 pp | [-5.21, +7.29] pp | [3, 6, 3] | +1.04 pp | 1.0000 |
| E2 | +0.00 pp | [-5.21, +5.21] pp | [3, 6, 3] | +9.38 pp | 1.0000 |
| E4 | +2.08 pp | [-2.08, +7.29] pp | [2, 9, 1] | +4.17 pp | 未核查 |
| E5 | -1.04 pp | [-3.12, +0.00] pp | [0, 11, 1] | +8.33 pp | 未核查 |
| E6 | -1.04 pp | [-4.17, +2.08] pp | [1, 9, 2] | +2.08 pp | 未核查 |
| E7 | +3.12 pp | [-2.08, +10.42] pp | [2, 9, 1] | +5.21 pp | 1.0000 |

没有通过预先写定的三个强对照及质量门。完整机器门如下。

| 对照 | 门槛证据 |
|---|---|
| E1 | {'minimum_3pp': False, 'interval_lo_gt_zero': False, 'holm': False, 'reasonable': True, 'joint': True, 'c2': True, 'novel': True, 'samecomp': None} |
| E2 | {'minimum_3pp': False, 'interval_lo_gt_zero': False, 'holm': False, 'reasonable': True, 'joint': True, 'c2': True, 'novel': True, 'samecomp': None} |
| E7 | {'minimum_3pp': True, 'interval_lo_gt_zero': False, 'holm': False, 'reasonable': True, 'joint': True, 'c2': True, 'novel': True, 'samecomp': None} |

即便某个结构或似然点估计变好，只有 1 个续训 Seed 和 12 个新开发目标。没有解除独立确认资格。D4 是相同 E3 候选池中 4/8 的独立系统层，仅与同池 D2 比，不将其收益归给 EAML。
