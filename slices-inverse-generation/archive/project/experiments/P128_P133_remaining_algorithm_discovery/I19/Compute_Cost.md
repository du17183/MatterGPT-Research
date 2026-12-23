# I19 计算成本

【已直接核查】CPU 方向记录 22.19 s，含本目录的评价和配置特有步骤。训练臂 2 个，所有可复用公共成本按原始回执计一次。GPU·h 0。

- Init · 平均目标调用 1.00 · 平均原生入口加 solver 1.67622 秒
- InitFixed · 平均目标调用 4.00 · 平均原生入口加 solver 1.67637 秒
- Unroll · 平均目标调用 4.00 · 平均原生入口加 solver 1.67651 秒
- P6Analytic · 平均目标调用 31.30 · 平均原生入口加 solver 1.67824 秒
- Stage1 · 平均目标调用 0.00 · 平均原生入口加 solver 1.68533 秒
- Stage2Ref · 平均目标调用 0.00 · 平均原生入口加 solver 2.36563 秒

[实际学习曲线与调用信息](Training_Curves.csv) · [结果](result.json) · [公共预算](../P134_Compute_Cost_Summary.md)。
