# P381–P386 交付导览

**STOP。** 共 75 批真实执行，其中暖态 40 批、冷态 8 批。资源消融/压力/工作负载 27 批。相对最强暖态基线 B5，完整批降时为 -2.15%（95% 区间 -7.03% 至 +2.65%），合理唯一 CIF/min 变化为 -1.83%（95% 区间 -5.31% 至 +1.73%）。S01 在四种开发负载子集中的 1/4 优于 LPT。 固定 CPU 工作负载和当前策略下，未达到预设的 5% 端到端收益门。  GPU 0 GPU·h，硬件异构门 HARDWARE_BLOCKED。P385 开启门未过。没有读取 P146 Final，独立工作负载未执行。

- [历史成本与预测](P386_P381_Historical_Profile.md)
- [异步调度实现](P386_Scheduler_Architecture.md) · [真实批次](P386_Async_Benchmark_Results.csv) · [基线](P386_Baseline_Comparison.csv)
- [配对效应](P386_Paired_Effects.csv) · [同会话敏感性](P386_SameSession_Sensitivity.csv) · [机制消融](P386_Ablation_Results.csv) · [资源](P386_Compute_Cost_Summary.md) · [各阶段测量边界](P386_Dev_Benchmark_Context.md)
- [Gold Anchor](P386_M01_GoldAnchor_Sidecar.md) · [论文定位](P386_Second_Contribution_Recommendation.md)
- [最终裁决](P386_GO_STOP_Decision.md) · [封存 SHA256](SHA256SUMS)

Gold Anchor 独立支线：**FAIL，本配方未通过冻结的开发概率门。** 新面板 112 个前缀，每层固定 16 个。已排除 P375/P376 结构身份和 P376 已用约化组成。固定 α=0.25，Gold path 的全局 TV 中位 0.00016。计算共 264 次 CPU 物理 forward。每个 α 重用同一精确教师分支计算，学生训练为零。
