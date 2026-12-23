# Fixed-K2 原创性审计

**结论。** 可作为范围明确的计算机推理搜索算法改进。冻结方法的可辨识部分是共同随机数下的字段级短脉冲提议、严格保存原 CFG 轨迹，以及以该轨迹为基准的约束选择。其背景是已成熟的采样搜索与终点评分。脉冲机制相对严格等算力重抽的独立收益仍待验证。

## 真实采样和可证明边界

设 `z=(a,f,H)`，`R` 包含 RNG。三条轨迹从同一 `(z400,R400)` 展开。原始 C0 保持三字段 CFG=2。GPulse 在 400–499 级把三字段降到 1.9。PPulse 在同窗只降低 pos，随后都恢复到 2。K=2 表示新增两个后缀，含 C0 一共三个候选。每级一个 Corrector 与一个 Predictor，逻辑 score 为 4400 vs 2000。获取多分配器和独立 C0 重放用了 11200/seed。依据为 [confirmatory_sampler.py:134](@WORKSPACE@/mattergen_v1_thesis_final/thesis_release/innovation1/method/confirmatory_sampler.py:134) 和 [冻结规则](@WORKSPACE@/mattergen_v1_thesis_final/thesis_release/innovation1/configs/frozen_method_manifest.json)。

SAFE-A 要求代理绝对误差下降超过 1e−6、评价有效性及 Stable 不低于 C0、双方 E-hull 有限且增量 ≤0.01 eV/atom。合格集按误差、策略 ID、分配顺序排序，无解直接返回已存 C0。于是按同一评价器报告的每对属性误差不增是选择规则的性质，53/128 真实接纳和幅度仍是实证。Novelty、MaxF 与 RMSD 并非选择硬约束。比较不同策略时，C0、选择器和可评价槽都须相同。见 [选择源码:44](@WORKSPACE@/mattergen_v1_thesis_final/thesis_release/innovation1/method/analyze_confirmation.py:44)。

## 最接近的工作

- MatterGen 方法及 Ho–Salimans 推导给出 conditional/unconditional score 的线性引导。字段脉冲修改后续反向转移提议，复用了 CFG 的既有能力。[MatterGen 原文](https://www.nature.com/articles/s41586-025-08628-5) · [官方代码](https://github.com/microsoft/mattergen) · [CFG 原文算法](https://arxiv.org/pdf/2207.12598)
- Kynkäänniemi 等让引导只在指定时间区间起作用。预置时间窗是已有策略，本地还有相同模型不同字段与 C0 保护的具体组合。[Guidance Interval，方法与区间消融](https://arxiv.org/html/2404.07724)
- Singhal 等的 §3.3 在中间状态按势重采样粒子，§3.2 对照 Best-of-N。Fixed-K2 只在预定 CP400 一次分叉，沿共同随机带比较先验指定后缀，用终点 SAFE-A，未估计奖励倾斜分布。[FK 原文](https://arxiv.org/html/2501.06848v3) · [官方代码](https://github.com/zacharyhorvitz/Fk-Diffusion-Steering)
- Levy 等的 Crystal DTS 直接覆盖 MatterGen、CFG 提议、中间态分叉和同预算比较。§3.1 对 proposal/target 差异做重要性回传与选择，§3.3 粗粒度分叉，补充 G.2/G.3 讨论时间及输出数。DiffGA 也在部分去噪态做遗传算子与代理分配。Fixed-K2 不共享其 MCTS、重采样或演化更新，只能主张固定单分叉合同及确切参考回退。优先次序不能依据本地文件时间推断。[DTS 原文](https://arxiv.org/html/2611.17462v1) · [官方源码](https://github.com/danielTLevy/MaterialDTS) · [DiffGA Methods](https://arxiv.org/html/2610.14999v1)

## 收益识别

C1-128 与其 398 输入复评支持整套方法相对单 C0 的代理改善。Random-K2 与 Linear-K2 使用相同分支预算，但策略来自脉冲库。Search128 的独立 Best-of-2 有 4000 score、两个终点，未严格匹配 4400 score 和三个终点；两个属性代理在该强对照上均无优效证据。现有数据无法把回退、更多机会、同 prefix 和脉冲各自分开。最直接的增量检验是固定 CP400 与 C0，额外两条改为新 RNG 的 g=2.0，保持三候选、同 SAFE-A 和同评价。参见 [历史重抽对照](@WORKSPACE@/mattergen_v1/research/fixed_k2_vs_reroll_20261111/full_report.md) · [第二代理](@WORKSPACE@/mattergen_v1/research/alignn_stage2b_retry_20261116/README.md) · [前置与成本](P224_Experiment_Gap_Analysis.md)。

文献访问 2026-12-05（Asia/Shanghai）。查新覆盖列出的最接近工作，不能据此作全域首创声明。
