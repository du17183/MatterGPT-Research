# 冻结系统基线

本轮对 288 条真实历史请求和 41,385 个 C2 状态记录了身份、相位和合法支持。历史 B2 连续批在同请求生成段的中位耗时 25.705→20.739 秒（−19.3%），纳入重建和去重后的合理唯一 CIF 吞吐 89.846→93.316/min（+3.86%）。三次测试共用同一历史请求集。这是后续端到端系统方法必须比较的运行点。[P108_B2_performance_baseline.md](../../P108_b2_grouped_prefix_drift/reports/P108_B2_performance_baseline.md)。

CPU 固定前缀计时可复核前向、mask、softmax 和状态更新。I04 的 CPU 新生成、P96、P0 和 ALIGNN 计时独立列出。各轮模型权重相同，新 GPU 计时为空。


- [冻结运行链](../P268_baseline_audit/P268_System_Architecture.md)
- [状态与约束](../P268_baseline_audit/P268_C2_State_Definition.md)
- [冻结运行链分项计时](../P268_baseline_audit/P268_GPU_CPU_Execution_Profile.md)
- [历史身份和划分](../P268_baseline_audit/P268_Data_Integrity.md)
- [资源可用性](../P268_baseline_audit/P268_Resource_Availability.md)

| 分组 | B1 请求 | 历史 B1 生成 s | 历史 B1 P96 增量 s | 代理计时归属 |
| --- | --- | --- | --- | --- |
| dev | 96 | 28.205429413821548 | 25.62344021582976 | aggregate all campaign arms, not B1 only |
| val | 96 | 7.339098776225001 | 38.24510712036863 | aggregate all campaign arms, not B1 only |
| disc | 96 | 8.842768433969468 | 37.34785187896341 | aggregate all campaign arms, not B1 only |
