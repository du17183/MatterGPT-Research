# 声明证据矩阵

| 主张 | 证据 | 科学边界 |
| --- | --- | --- |
| 集合边际收益驱动的预算分配 | [N01](N01_adaptive_generation_budget/Pilot_Results.md) | 主预算平均 8 与每组上限 8 相等，约束令每组必须分配 8。Oracle 的零差属于可行域退化。平均 4 的辅助回放中经验法和 UCB 均达到 +4.17pp Oracle，MLP 为 −2.08pp；没有在线独立增量。 |
| 周期拓扑局部编辑 | [N02](N02_periodic_graph_editing/Pilot_Results.md) | 当前单边局部模型的 D4 合格新唯一差为 ordinary_infill 2.08pp, random_edit -12.50pp, CURRENT -33.33pp。随机编辑和完整重生成的差值族区间上界均小于 0。STOP 限于当前单边模型。样本仅 16 组成，已有真实原件的比较还未覆盖开启原件获取的代价。 |
| 性质引导 SMC | [N03](N03_sequential_monte_carlo/Pilot_Results.md) | 预先指定的第 24 token 读出 AUC +0.080，区间跨零。48/72 的正向结果属于晚期诊断，不能替换早期门或证明同等总成本下的搜索收益。 |
| 周期原型检索增强 | [N04](N04_retrieval_augmented_generation/Pilot_Results.md) | 严格组成留出目标中 0／64 拥有同组成已认证的 Train 模板。直接检索可以生成基线表，得出的都是库内复制；未验证能够跨组成映射的周期图编辑。 |
| 可辨识性主动获取 | [N05](N05_identifiability_active_learning/Pilot_Results.md) | 在极低标签预算 96 时观察到 +8.60% 归一化同组成预测误差下降；128/192/320 档没有一致增益。已标锚点不计新增开销且各臂共享。此处是回顾性 CPU 标签获取，未验证自由生成和真实标注成本，因此不具备第二创新点正式资格。 |
| 不完整属性标签 | [N06](N06_partial_label_generation/Pilot_Results.md) | 未取得一份可用于同合同训练、真实缺失模式可识别的样本表。合成遮蔽只通过接口验证。 |
| 层次周期事件 Tokenizer | [N07](N07_hierarchical_periodic_tokenizer/Pilot_Results.md) | 当前实现真实编解码和逐事件 C2 审核通过；实际主干 suffix 步相对 BPE -23.15%。但最终合理性下降 -13.54pp，95% CI [-22.92,-5.21]，压缩首选实现触碰质量护栏。 |
| C2 状态感知推测解码 | [N08](N08_state_adaptive_speculative_decoding/Pilot_Results.md) | P33 精确版的已配对 token 吞吐提高，端到端合理唯一/min 从 141.47 降至 121.60，状态草稿没有独立优势。当前冻结后端的 Amdahl 界与 CPU 结构瓶颈使重复大规模开发缺乏证据。 |
| 搜索策略蒸馏 | [N09](N09_search_policy_distillation/Pilot_Results.md) | 没有同时具有公平独立增益与分支可观测概率的搜索教师。 |
| 周期图等价终点 GFlowNet | [N10](N10_equivalence_aware_gflownet/Pilot_Results.md) | 有限周期图终点有明显序列化概率偏差，标准流已经完全校正。‘每条路径再按路径数倒数罚’在该可枚举反例中造成偏差。这里只停止该附加校正，真实数据 GFlowNet 尚未做。 |
