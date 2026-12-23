# 论文声明与证据

| 表述 | 证据等级 | 依据 | 局限 |
| --- | --- | --- | --- |
| C2 继续作为第一创新点，D4 为候选选择模块 | 已直接核查 | 冻结历史据及当前任务 | 不同阶段两种 B2 命名分别记录 |
| 历史 B2 中位生成耗时低 19.3%，端到端吞吐高 3.86% | 已直接核查 | P108_B2_performance_baseline | 公共 P96 和查重显著影响端到端增益 |
| 末尾修复新候选可重建但未显示对重抽的公平增益 | 由数据推断 | I04 12 次真实请求、三臂和资源收据 | 四个已筛出的历史原生终止失败，三臂预算不同 |
| 局部 C2 存在短尾条件分布偏差 | 已直接核查 | I02 固定短尾 oracle；I03 重要采样 | 两步结构合法性诊断，不能推出完整晶体质量 |
| I14 约束微基准低 29.5% | 已直接核查 | P282 同轨迹同容量 CPU | 低于 30% 预注册门，未测试 GPU 和端到端 |
| I18 与最强模板在留出首16检查的点估计持平 | 已直接核查 | I18_strong_template_effects.csv | 固定注入小家族，真实缺陷增益未知 |
| I07–I12 有真实 GPU 加速 | 未核查 | 真实设备不可用 | 不得引用 CPU 计时、CUBIN 或历史 GPU 证据证明新实现加速 |
| 本批候选支持独立第二创新点 | 由数据推断 | P289 复核与 20 项总表 | 未达到新增机制、强基线、实际收益三项交集 |
| 新方法有 DFT 性质改善 | 未核查 | I04 只有 P0/ALIGNN 和几何输出 | 代理只能陈述冻结代理口径 |

[P290_20_Directions_Comparison.csv](P290_20_Directions_Comparison.csv) · [P289_GO_STOP_Decision.md](../P289_strong_baseline_confirmation/P289_GO_STOP_Decision.md) · [P108_B2_performance_baseline.md](../../P108_b2_grouped_prefix_drift/reports/P108_B2_performance_baseline.md)。
