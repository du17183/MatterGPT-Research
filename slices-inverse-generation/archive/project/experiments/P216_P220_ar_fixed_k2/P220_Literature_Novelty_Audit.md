# 原创性与直接先例

核查日期 2026-12-05（Asia/Shanghai）。模型与内部项目证据的文件路径均相对于此目录。

| 路线 | 实质关系 | 原始来源 |
|---|---|---|
| Best-of-N / 验证器搜索 | 多次采样后同一终端评分本身已有。必须用同参考、同守卫、同成本的完整独立样本分离共享前缀增量。 | [Snell et al.](https://arxiv.org/abs/2408.03314) |
| Branch-and-Bound 自回归搜索 | 利用模型分数上界做精确搜索有直接先例。本方法按预算生成两个分支，没有全局最优保证。 | [Stahlberg and Byrne](https://aclanthology.org/D19-1331/) |
| Lookahead | 批并行的精确后续词生成旨在保留原模型采样；本方法外部选择会改变端点分布。 | [Fu et al.](https://arxiv.org/abs/2402.02057) |
| FUDGE / classifier-guided decoding | 用属性分类器调整部分序列的预测概率属于推理控制先例。这里偏移的是原生输入条件，随后进行原目标的端点评分，本轮没有训练未来判别器。 | [Yang and Klein](https://arxiv.org/abs/2104.05218) |
| Diverse Beam Search | 利用跨束多样性扩展已有。本方法没有跨束多样性奖励，固定 C0 也不是 beam 优胜者。 | [Vijayakumar et al.](https://arxiv.org/abs/1610.02424) |
| Self-consistency | 多路径生成后聚合有先例；本方法由结构与属性代理确定终端选择。 | [Wang et al.](https://arxiv.org/abs/2203.11171) |
| 自回归树搜索 | 在完整语义单元上展开树结构已有，本方法限制一次分叉、两条续写。 | [Yao et al.](https://arxiv.org/abs/2305.10601) |
| KV 前缀共享和状态机 | RadixAttention 复用快照与压缩状态机提供直接先例。按条件正确重算及复制可变 C2 状态是必要的实现正确性。 | [Zheng et al.](https://arxiv.org/abs/2312.07104) |
| 约束自回归 | 增量解析拒绝非法前缀有直接先例。C2 是这一项目已冻结的第一创新点。 | [Scholak et al.](https://aclanthology.org/2021.emnlp-main.779/) |
| 精确投机解码 | 验收校正后的分布等价是另一目标。AR-Fixed-K2 不保持 C0 的输出分布，C0 保留只保护特定回退。 | [Chen et al.](https://arxiv.org/abs/2302.01318) |
| 参考保留与 SAFE-A | 原 MatterGen 已有共同 C0、克隆状态、约束择优、回退。迁移不能把上述机制再次计作全新贡献。 | [原实现](P220_Fixed_K2_Source_Audit.md) |
| 本项目直接基线 P157 | 已在 64 个真实前缀检验相同 C2 状态的短续写，使用复制 KV。固定预算 D4 合格唯一产出 2.562 vs 独立采样 2.719，配对相对差 −5.75%，95% CI [−15.73%, 2.44%]。本轮差别是保留未经扰动的 C0 和重新预填的双目标偏移。历史不同 checkpoint、选择与预算，不能用 P157 替代本轮证据。 | [P157 报告](../P154_P158_high_potential_refinement/P158_Late_Prefix_Intervention_Analysis.md) |

【由数据推断】可独立检验的增量是 C2 完整边界上的固定原目标参考保护与双目标条件偏移，是否能提高等预算合格唯一 CIF 的产出。克隆状态、缓存、候选产生及回退的单独存在不支持原创性。改变组成必须另测，因为共享第一条完整边已经固定节点列表。保护只直接约束被显式核验的终点，不能保证 Novelty、代理外属性或 DFT。
