# 1　查重与方向选择

## 为什么只试这个问题

从 P96 开发面板的既有阶段分析看，强化 NumPy 下有限差分求解只占约 2.43%，GFN-FF 原生初始化占 68.74%。后者含短环及很多其他计算，绝不能整块归给电荷求解。P353 在 5 个输入上记录过 LAPACK 子阶段，但未核对重复求解的是哪些方程。于是本轮只检查电荷请求中的同一输出能否被数学证明，以及这种证明在成熟复用之外的价值。未重开短环优化。

| 已有证据 | 本次排除的机制 |
|---|---|
| Q01、Q07、Q09，W40–42 | Q01 该池事后数量上限 161 → 165，仅 2.48%。不再更改路由、局部采样、交叉、编辑或图模式条件。 |
| Batch01–16 | 不重启网络模块批量替换、标准等价似然、周期格检测与 PM-DFM。D4 的固定池多样性可用精确 Max-Sum 强基线覆盖。 |
| 风险迁移、HNF、轨迹、跨精度、窗口、偏好 | 既有匹配、可辨识性、预测与净交付限制不变。本轮不访问评价后标签来决定在线复用。 |
| W49-A、并发上界 | 保留 I11，未更改加载、计算调度或并发策略。 |
| Phase 2 及 B3 专项复核 | 完整时间相对强化 NumPy 为 −0.35% 和 +0.53%，没有再优化差分列或改动严格预算。 |
| P357 Q03、Q05、Q07 | 切分整张拓扑再初始化、重编号后直接替代、假设变更只影响局部均有数值风险。本轮保持原图、顺序和整套参数。 |
| 最近三轮短环实验 | 保留已有实测与代码。没有改环遍历、双限额或块布局。 |

[35 份决策及基准报告索引](config/history.sha256)对应工作区原文件。复查已有 10,421 份路径摘要，补查后续四轮源码和报告，合计 10,555 个路径、9,609 个不同内容摘要。[扫描索引](results/history.csv)中电荷与求解关键词命中 8 个，约束消元、分划等相关词命中 15 个，GFN/NBF 相关 353 个，集合有重合。逐条查看[邻近片段](results/near.csv)后，P316、P337 涉及静电作用，P347 提过 EEQ 计时，P353 的观察器统计 DSYTRF 等调用次数和时间。未发现同一守恒投影证书和输出复用实测。此为已索引代码和报告范围内查重，不能证明外部首创。

## 成熟方法竞争边界

- GFN-FF 本身及拓扑电荷计算有公开来源，见 [Spicher 与 Grimme 原论文](https://onlinelibrary.wiley.com/doi/full/10.1002/anie.202004239) 和 [上游项目](https://github.com/pprcht/gfnff)。本机使用 [d88b139 的初始化逻辑](https://github.com/pprcht/gfnff/blob/d88b1393e6464c3d3164cf85968ff9261a7e00c0/src/gfnff_ini.f90#L771-L825) 加拓扑导出补丁，[清单](data/evidence/portable_manifest.json)锁定来源。复查本地另存的[后续上游快照](https://github.com/pprcht/gfnff/blob/4e6131fff8f29da89d7065b0257b68fcdaf3ee4f/src/topo/ini.f90#L657-L699)也有逐片段置零求解的逻辑。计时只针对本机冻结版。
- [Chen 与 Martínez 的电荷守恒分析](https://arxiv.org/abs/0903.1294)已讨论受约束电荷体系的解析消元。粒子网格电荷均衡已有[专门的高效算法](https://pubs.acs.org/doi/full/10.1021/acs.jctc.4c00334)。电荷守恒与约束消元本身不能作为原创依据。
- [LAPACK 的 DSYTRF](https://www.netlib.org/lapack/explore-html/d8/d0e/group__hetrf_ga431b081d6c9c48af82ec003a7d3070ff.html) 与 [DSYTRS](https://www.netlib.org/lapack/explore-html/d4/d30/group__hetrs_gad78145fc1575efc7f4bc09896deb65ff.html) 已分离分解和多右端求解。相同输入的缓存、选择性跟踪依赖也有成熟研究，见 [Selective Memoization](https://www.cs.cmu.edu/~rwh/papers/memoization/jul02.pdf)。即使直接复用加速很多，也只能认定有系统价值。
- 重编号同构与线性方程降维有[颜色细化等既有研究](https://arxiv.org/abs/1307.5697)。本次以原始加权方程同构作为更简单的解释，映射后逐项验证矩阵和右端。没有把同构库调用包装成算法贡献。

只有出现输入变化、普通复用与同构失效、额外判据仍能安全证明消费者结果不变、而且成本收益可重复时，独立研究才有下一步。该条件在本次数据上没有成立。
