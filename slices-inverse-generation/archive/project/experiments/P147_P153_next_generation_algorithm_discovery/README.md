# P147–P153 实验归档

**本轮没有方向同时通过独立算法门与实际系统门。N05 只保留独立、低预算复验资格。正式三 Seed 未获放行。**

| 编号 | 机制 | 状态 | 实际证据规模 | 主要限制 |
| --- | --- | --- | --- | --- |
| N01 | 集合边际收益驱动的预算分配 | DATA_BLOCKED | 128 历史组成；64 配对回放，Kmax=8 | 主预算平均 8 与每组上限 8 相等，约束令每组必须分配 8。Oracle 的零差属于可行域退化。平均 4 的辅助回放中经验法和 UCB 均达到 +4.17pp Oracle，MLP 为 −2.08pp；没有在线独立增量。 |
| N02 | 周期拓扑局部编辑 | STOP | 24018 个合法上下文；16 组成×4 臂×8，单训练 Seed | 当前单边局部模型的 D4 合格新唯一差为 ordinary_infill 2.08pp, random_edit -12.50pp, CURRENT -33.33pp。随机编辑和完整重生成的差值族区间上界均小于 0。STOP 限于当前单边模型。样本仅 16 组成，已有真实原件的比较还未覆盖开启原件获取的代价。 |
| N03 | 性质引导 SMC | INCONCLUSIVE | 3,072 条 C2 请求；按 128 组成分组 | 预先指定的第 24 token 读出 AUC +0.080，区间跨零。48/72 的正向结果属于晚期诊断，不能替换早期门或证明同等总成本下的搜索收益。 |
| N04 | 周期原型检索增强 | DATA_BLOCKED | 19508 Train 原型；64 查询 | 严格组成留出目标中 0／64 拥有同组成已认证的 Train 模板。直接检索可以生成基线表，得出的都是库内复制；未验证能够跨组成映射的周期图编辑。 |
| N05 | 可辨识性主动获取 | CONDITIONAL_GO | 170 留出组成×3 个采集随机序列，CPU 标签模拟 | 在极低标签预算 96 时观察到 +8.60% 归一化同组成预测误差下降；128/192/320 档没有一致增益。已标锚点不计新增开销且各臂共享。此处是回顾性 CPU 标签获取，未验证自由生成和真实标注成本，因此不具备第二创新点正式资格。 |
| N06 | 不完整属性标签 | DATA_BLOCKED | 24324 认证双标，部分标 0 | 未取得一份可用于同合同训练、真实缺失模式可识别的样本表。合成遮蔽只通过接口验证。 |
| N07 | 层次周期事件 Tokenizer | STOP | 24,324 无损；32×8×4 真实请求；一个训练 Seed | 当前实现真实编解码和逐事件 C2 审核通过；实际主干 suffix 步相对 BPE -23.15%。但最终合理性下降 -13.54pp，95% CI [-22.92,-5.21]，压缩首选实现触碰质量护栏。 |
| N08 | C2 状态感知推测解码 | STOP | 既有 P33 48 配对与 P109 240 请求三复测，当前 128 CPU 重放 | P33 精确版的已配对 token 吞吐提高，端到端合理唯一/min 从 141.47 降至 121.60，状态草稿没有独立优势。当前冻结后端的 Amdahl 界与 CPU 结构瓶颈使重复大规模开发缺乏证据。 |
| N09 | 搜索策略蒸馏 | DEPENDENCY_BLOCKED | 强教师合格数 0 | 没有同时具有公平独立增益与分支可观测概率的搜索教师。 |
| N10 | 周期图等价终点 GFlowNet | STOP | 8 严格有限路径与 8 DAG 状态 | 有限周期图终点有明显序列化概率偏差，标准流已经完全校正。‘每条路径再按路径数倒数罚’在该可枚举反例中造成偏差。这里只停止该附加校正，真实数据 GFlowNet 尚未做。 |


GPU 总用量 0.063567 GPU·h。历史目录索引 142 项。160 Final 未读取。

- [P153_Adaptive_Budget_Analysis.md](P153_Adaptive_Budget_Analysis.md)
- [P153_Algorithm_Comparison.csv](P153_Algorithm_Comparison.csv)
- [P153_All_10_Directions_Results.md](P153_All_10_Directions_Results.md)
- [P153_Claim_Evidence_Matrix.md](P153_Claim_Evidence_Matrix.md)
- [P153_Compute_Cost_Summary.md](P153_Compute_Cost_Summary.md)
- [P153_Data_Efficiency_Comparison.md](P153_Data_Efficiency_Comparison.md)
- [P153_Final_Innovation_Ranking.md](P153_Final_Innovation_Ranking.md)
- [P153_GO_STOP_Decision.md](P153_GO_STOP_Decision.md)
- [P153_Generation_Quality_Comparison.md](P153_Generation_Quality_Comparison.md)
- [P153_Graph_Editing_Analysis.md](P153_Graph_Editing_Analysis.md)
- [P153_Independent_Mechanism_Analysis.md](P153_Independent_Mechanism_Analysis.md)
- [P153_Inference_Efficiency_Comparison.md](P153_Inference_Efficiency_Comparison.md)
- [P153_Literature_Novelty_Audit.md](P153_Literature_Novelty_Audit.md)
- [P153_Optional_Formal_Confirmation_Protocol.md](P153_Optional_Formal_Confirmation_Protocol.md)
- [P153_Periodic_Tokenizer_Analysis.md](P153_Periodic_Tokenizer_Analysis.md)
- [P153_Training_Efficiency_Comparison.md](P153_Training_Efficiency_Comparison.md)
