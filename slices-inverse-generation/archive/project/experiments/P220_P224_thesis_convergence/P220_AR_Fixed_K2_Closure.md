# 当前 AR-Fixed-K2 迁移版本关闭

**STOP_CURRENT_VERSION。P219 NOT_RUN。** 本裁决记录后续研究取舍，保持 P218 的 INCONCLUSIVE 原判及原报告。16 个开发目标选出首条完整边后分叉、双属性偏移；发现阶段独立 32 个目标、384 个候选请求，每个方法每目标 1 个输出。GPU 总持卡 166.421 秒，0.046228 GPU·h。

| 对照 | 合格唯一 CIF | 相对 M5 的差异 |
|---|---:|---|
| C0 单路径 | 15/32 | M5−C0 +3.125 pp，95% CI [0, 9.375] |
| M5 AR-Fixed-K2 | 16/32 | — |
| M2 独立 Best-of-3 | 23/32 | M5−M2 −21.875 pp，95% CI [−37.5, −9.375] |
| 独立组件成本回放 | 18/32 | M5−回放 −6.25 pp，95% CI [−18.75, 6.25] |

实际实时等墙钟对照未运行。候选数对照已经显示不足，继续后续阶段缺少科学依据。目标级 W/T/L 0/25/7，合理 CIF 率 30/32 对 32/32。28/64 偏移槽超过训练支持界，22/32 回退 C0。偏移两分支均有可比周期图的仅 6 个目标，其中 5 对图异、1 对相同。共享到首条完整边已固定已声明组成。完整重抽还可改变组成。这些观察支持“有效提议数和探索域受限”的解释，无法把劣势唯一归因到支持域或固定组成。

MatterGen C1-128 属于完全不同的冻结模型、同扩散噪声控制与质量评价，AR 结果不用于改判。保留原始数据及所有失败，D4 合并也未放行。

[原 P218 续跑报告](@PROJECT_ROOT@/experiments/P216_P220_ar_fixed_k2/P220_compute-2_GPU0_RESUME.md) · [逐目标](@PROJECT_ROOT@/experiments/P216_P220_ar_fixed_k2/P218_pilot_generation/P218_Per_Target.csv) · [配对区间](@PROJECT_ROOT@/experiments/P216_P220_ar_fixed_k2/P218_pilot_generation/P218_Equal_Budget_Results.csv)
