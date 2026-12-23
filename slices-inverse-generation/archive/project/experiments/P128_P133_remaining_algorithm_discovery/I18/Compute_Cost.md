# I18 计算成本

【已直接核查】CPU 方向记录 19.96 s，含本目录的评价和配置特有步骤。训练臂 1 个，所有可复用公共成本按原始回执计一次。GPU·h 0。

- NativeFD · 平均目标调用 1129.02 · 平均原生入口加 solver 2.21800 秒
- FixedGD · 平均目标调用 53.55 · 平均原生入口加 solver 1.68340 秒
- P6Analytic · 平均目标调用 31.30 · 平均原生入口加 solver 1.67813 秒
- Learning · 平均目标调用 53.55 · 平均原生入口加 solver 1.69238 秒
- Monotone · 平均目标调用 93.92 · 平均原生入口加 solver 1.69045 秒

[实际学习曲线与调用信息](Training_Curves.csv) · [结果](result.json) · [公共预算](../P134_Compute_Cost_Summary.md)。
