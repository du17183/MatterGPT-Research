# P251 真实等价身份

【已直接核查】P29 的 1,734/1,847 是至少有一个被准入替代的训练晶体组。恢复 6,904 个替代字符串和 238 个验证组。11 对旧异常涉及 cif_0308、cif_1081、cif_1478，原几何核验和排除收据保留。P29 的动态增强相对规范 MLE 把 C2 合理唯一从 21/24 降到 14/24，同时改善替代序列 NLL。训练各臂 463 个更新、11,082 个结构曝光和 1,604,730 个有效监督 Token。

【已直接核查】新 P251 上 768 Train 和 384 Validation 都有三个可认证的同身份视图，Train/Validation 组成和源 CIF 摘要无交叉。Train 长 15–375、Validation 长 22–392。原子、边、每个端点及整数周期平移的多重集完全一样，并绑定同一个已认证的 CIF 源和图元组摘要。没有跨结构合并。此证书不试图保证任意顺序的独立重建对数值结果逐位等价。

【由数据推断】有限轨道中 Train 和 Validation 均有 39.32% 的样本 ESS≥1.2。Validation 319/384 仍以原序优胜。有限轨道有效视图数 3 与完整晶体等价类大小分开报告。新轨道无重复字符串。历史 P63 三 Seed 在有限两视图上已检验软与硬选择，不能把新三视图的概率公式写成首次。

[历史对账](../P251_equivalence_data_audit/historical_receipt.json) · [P29 训练与生成](../../P29_serialization_cfg/reports/P29_decision.md) · [P63 三 Seed](../../P63_eml_multiseed_mechanism_attribution/reports/P63_final_decision.md) · [P105 轨道估计](../../P105_equivalence_class_marginal_likelihood/reports/P105_final_decision.md)
