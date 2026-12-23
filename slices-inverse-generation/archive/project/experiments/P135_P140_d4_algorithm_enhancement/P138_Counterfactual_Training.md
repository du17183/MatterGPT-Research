# P138 反事实条件训练

26,901 个可绑定源结构的双属性标签，包含 P81 已接纳 24,522 行。固定最低形成能差异 0.35 eV/atom 与带隙差异 0.50 eV，按同组成、同晶系、不同 CIF SHA，找到 241 对、104 组。能逐结构确认同计算协议的组为 0，低于 64 组门槛。缺少可认证的泛函、能量修正与具体计算任务身份。

拟议交叉负样本目标为 `L_MLE + λ softplus(−[ℓ(xa,ca)−ℓ(xa,cb)+ℓ(xb,cb)−ℓ(xb,ca)])`，序列对数概率按长度归一。等计算量 MLE、可信负条件、同组成交叉匹配和 D2/D4 生成消融均 NOT_RUN。D408 STOP。现有 12 个前缀只能支持条件敏感性的局部描述。详见 [标签表](D408_counterfactual_condition_training/same_composition_property_pairs.csv)。
