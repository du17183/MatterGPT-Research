# D4 五种选择流程及组件

P111 的 D2、D3 和 D4，P112 的跨基座，P113 的训练×选择，P115 的四臂已支持同池对比。历史组合没有完整拆分 D4 的过滤、锚点、MaxMin 与回退。本轮在全部可用 P115/P116 MLE 同池按固定程序重放，P113 的 MLE+C2 池已经作为 P115 的组成部分纳入，避免重复计数。历史 P112/P113 的非 MLE 仍作为任务适用范围的不同训练对照。

主表用 C2、K8、R3。五条核心流程为 D2、过滤随机、过滤锚点后随机、过滤锚点＋MaxMin 无回退、完整 D4。为隔开比较中的质量排序变化，过滤额外用同随机排列的未过滤选择作诊断。每个随机流程 16 个同 RNG 排列。可靠的对比单位为目标块；比例差 0.01 等于 1pp，指纹距离原量纲。每个不满槽位仍留 R 分母；回退差同时改变填满率和池外质量，而质量护栏仍按原冻结 D4 与 D2 的部署差评价。

| cohort | component | metric | n_targets | delta | ci95 |
|---|---|---|---|---|---|
| P115 | quality-filter width | valid | 104 | -0.27898 | [-0.36859,-0.19164] |
| P115 | quality-filter width | unique_ratio | 104 | -0.27471 | [-0.35944,-0.19284] |
| P115 | quality-filter width | geometry | 104 | -0.02097 | [-0.03079,-0.01166] |
| P115 | quality-filter width | joint | 104 | -0.09328 | [-0.15331,-0.03779] |
| P115 | quality-filter width | used_fraction | 104 | -0.35256 | [-0.44444,-0.26282] |
| P115 | quality-anchor | valid | 104 | +0.00000 | [+0.00000,+0.00000] |
| P115 | quality-anchor | unique_ratio | 104 | -0.00247 | [-0.00728,+0.00234] |
| P115 | quality-anchor | geometry | 104 | -0.00044 | [-0.00264,+0.00175] |
| P115 | quality-anchor | joint | 104 | +0.00354 | [+0.00067,+0.00788] |
| P115 | quality-anchor | used_fraction | 104 | +0.00000 | [+0.00000,+0.00000] |
| P115 | MaxMin | valid | 104 | +0.00000 | [+0.00000,+0.00000] |
| P115 | MaxMin | unique_ratio | 104 | +0.03839 | [+0.02390,+0.05389] |
| P115 | MaxMin | geometry | 104 | +0.02576 | [+0.01894,+0.03328] |
| P115 | MaxMin | joint | 104 | +0.00234 | [-0.00140,+0.00688] |
| P115 | MaxMin | used_fraction | 104 | +0.00000 | [+0.00000,+0.00000] |
| P115 | fallback | valid | 104 | +0.35043 | [+0.26068,+0.44231] |
| P115 | fallback | unique_ratio | 104 | +0.32585 | [+0.24038,+0.41453] |
| P115 | fallback | geometry | 104 | +0.02066 | [+0.01452,+0.02747] |
| P115 | fallback | joint | 104 | +0.17628 | [+0.11538,+0.24252] |
| P115 | fallback | used_fraction | 104 | +0.35256 | [+0.26282,+0.44444] |
| P115 | overall | valid | 104 | +0.00000 | [+0.00000,+0.00000] |
| P115 | overall | unique_ratio | 104 | +0.08120 | [+0.05342,+0.11004] |
| P115 | overall | geometry | 104 | +0.04095 | [+0.02873,+0.05458] |
| P115 | overall | joint | 104 | -0.00107 | [-0.00641,+0.00321] |
| P115 | overall | used_fraction | 104 | +0.00000 | [+0.00000,+0.00000] |
| P116 | quality-filter width | valid | 128 | +0.05669 | [+0.02447,+0.08561] |
| P116 | quality-filter width | unique_ratio | 128 | +0.04986 | [+0.01763,+0.07894] |
| P116 | quality-filter width | geometry | 128 | +0.00881 | [+0.00463,+0.01312] |
| P116 | quality-filter width | joint | 128 | +0.05170 | [+0.02544,+0.07612] |
| P116 | quality-filter width | used_fraction | 128 | -0.04514 | [-0.07552,-0.02083] |
| P116 | quality-anchor | valid | 128 | +0.00000 | [+0.00000,+0.00000] |
| P116 | quality-anchor | unique_ratio | 128 | +0.00233 | [-0.00174,+0.00646] |
| P116 | quality-anchor | geometry | 128 | +0.00120 | [-0.00092,+0.00360] |
| P116 | quality-anchor | joint | 128 | +0.00385 | [+0.00071,+0.00770] |
| P116 | quality-anchor | used_fraction | 128 | +0.00000 | [+0.00000,+0.00000] |
| P116 | MaxMin | valid | 128 | +0.00000 | [+0.00000,+0.00000] |
| P116 | MaxMin | unique_ratio | 128 | +0.01964 | [+0.01232,+0.02827] |
| P116 | MaxMin | geometry | 128 | +0.04088 | [+0.03532,+0.04670] |
| P116 | MaxMin | joint | 128 | +0.00353 | [-0.00168,+0.00928] |
| P116 | MaxMin | used_fraction | 128 | +0.00000 | [+0.00000,+0.00000] |
| P116 | fallback | valid | 128 | +0.03646 | [+0.01389,+0.06510] |
| P116 | fallback | unique_ratio | 128 | +0.03646 | [+0.01389,+0.06510] |
| P116 | fallback | geometry | 128 | +0.00308 | [+0.00122,+0.00536] |
| P116 | fallback | joint | 128 | +0.03299 | [+0.01302,+0.05816] |
| P116 | fallback | used_fraction | 128 | +0.04514 | [+0.02083,+0.07552] |
| P116 | overall | valid | 128 | +0.00000 | [+0.00000,+0.00000] |
| P116 | overall | unique_ratio | 128 | +0.04948 | [+0.03299,+0.06858] |
| P116 | overall | geometry | 128 | +0.05090 | [+0.04233,+0.06009] |
| P116 | overall | joint | 128 | -0.00174 | [-0.00781,+0.00434] |
| P116 | overall | used_fraction | 128 | +0.00000 | [+0.00000,+0.00000] |

选用首次通过的冻结正式 D4，未根据本表更改组件或 R。无回退的合格项已用尽时删去回退会降低填满率；回退是否增加实际有效、唯一性和几何距离可从本表并列判断。此处是既有池的选择因果对照，不能估计在线换生成器或其他分布后的效应。全部 C0/各质量指标及 CPU 计时见 [完整配对表](data/ablation_effects.csv) · [逐池](data/by_pool.csv)。
