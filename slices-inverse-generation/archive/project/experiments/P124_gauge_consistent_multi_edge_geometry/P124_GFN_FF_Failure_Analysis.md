# P124 为什么额外约束未带来稳定重建收益

原 P123 **13/48** 的全边解已采用正确树规约。P124 按原定义复现 **13/48**，与旧 SPD 最大差 7.77e-16。其中以 >1e−12 排除舍入时为 **11/48**，4 个为相等，33 个变差。新增错规约 B3 只作负控（全体 SPD 中位 2.165），规约正确的 B4 中位 0.1558，原生初值 0.1197。持出 B4 仅 2/8 实质改善。按原生初值减 B4 的全体平均配对差 -0.06848，95% CI [-0.1361, -0.01435]。

**有更多独立方程和知道正确长度是两个条件。** 给定真值长度的诊断主要回答“G 可以从哪些方向被约束”。实际 LS 用已存 GFN-FF 目标，和注册 CIF 的对应边长 RMS 差中位 0.2343 Å。固定原始 F 后，最优无约束 LS 的剩余平方长度约束 RMS 中位 1.122 Å²。有标签的边多会添加方程，无法自动校正目标误差、移动 F、补角项或补非键斥力。原生还限制晶胞独立度和 cocycle 的边界。

排除数值平局标准后 37 条未取胜，诊断标签可以同时出现，不能把共现当因果。A/I 的旧规约疑问已按负控单列。E 缺局部鞍点证据，简化问题是线性凸残差。G 未验证为参数不适合。H 记录过定方程且残差仍正，不声明“全边过强”是原因。

| 与失败同存的可测现象 | 个数 |
| --- | --- |
| B_omitted_native_targets_present | 32 |
| C_observed_GFN_vs_CIF_target_mismatch | 36 |
| D_native_F_changes_but_simplified_F_fixed | 32 |
| F_proven_SPD_or_condition_rejection | 2 |
| H_overdetermined_with_nonzero_LS_residual | 34 |

[48 例身份与共同评价](P124_48_Case_Comparison.csv) · [失败分类](P124_Failure_Case_Registry.csv) · [真实目标/约束](P124_Objective_Consistency.md) · [旧目标和原生 Stage 2](data/48_targets_identity.jsonl.gz)。
