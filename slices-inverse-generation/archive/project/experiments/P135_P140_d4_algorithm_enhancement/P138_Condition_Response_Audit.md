# P138 冻结模型条件响应

固定 9301 权重 f3714a035ae043cdc678cd1d0579df5e3428f235eb08acc64dcdc170bb14d191、12 个组成和晶系相同的配对输入，形成能条件取中心值 ±0.35 eV/atom，实际执行 6 次物理前向。三个前缀位置 mean TV 为 0.044514、0.001723、0.009132。采样接口对新增带隙键返回 `Frozen main-head condition schema`。因此当前主模型能接收形成能，参考带隙是后验评价字段。TV 只能说明预测被条件影响。

历史 P17 Cross-Attention、P21/P22 RBF、P40 条件与组成、P42 同组成残差、P76 BSP、P82 监督规模已有查重。此次固定同一个 checkpoint 和同一前缀变因。详见 [配对结果](D408_counterfactual_condition_training/paired_frozen_condition_logits.csv)、[历史表](data/history_overlap.csv)。
