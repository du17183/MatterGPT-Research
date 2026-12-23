# 原创性近邻审计 · 2026-12-06

- PICARD 与输入依赖语法的 GCD 展示在线前缀约束。Grammar-Aligned Decoding 区分动态筛选后的局部概率与整个合法语言的条件分布。APCL 使用本地原 C2 的**局部**支持，训练里的合法 CE 并不等于全序列 grammar likelihood。[PICARD 论文](https://aclanthology.org/2021.emnlp-main.779/) · [作者解析器代码](https://github.com/ServiceNow/picard) · [GCD 论文](https://aclanthology.org/2023.emnlp-main.674/) · [Grammar-Aligned Decoding](https://arxiv.org/abs/2405.21047)
- Unlikelihood Training 对不想生成的 Token 加负向训练项。APCL 的完整 CE 与合法 CE 差值是 I13 已有的掌握非法质量的精确公式。选择保留多大非法惩罚需要与固定、随机和不加 KL 控制比较。[Unlikelihood 原文](https://arxiv.org/abs/1908.04319)
- 教师软分布蒸馏、TRPO 的 KL 约束与 RLHF 的参考 KL 早已有独立先例。TRPO 是更新约束，APCL 是有限强度监督正则。自适应权重也是已有调节思想，不能因输入是 C2 状态而直接声称方法原创。[经典蒸馏](https://arxiv.org/abs/1503.02531) · [TRPO](https://arxiv.org/abs/1502.05477) · [InstructGPT](https://arxiv.org/abs/2203.02155) · [DoReMi](https://arxiv.org/abs/2305.10429)
- Kim 和 Rush 将教师完整序列作为学生训练标签。BOND 与 BoNBoN 界定多个候选的最优抽样分布与其蒸馏先例。I18 的独立假设只限晶体 E3 去重、簇平衡与目标均衡能否在同池对照下增加单路径端点价值。[Sequence-Level KD](https://aclanthology.org/D16-1139/) · [BOND 原文](https://arxiv.org/abs/2407.14622) · [BoNBoN 原文](https://arxiv.org/abs/2406.00832)
- RAML 用指数化的任务奖励分布构造监督样本，DAgger 通过 learner 状态分布进行数据聚合。I18 是冻结教师、已认证端点集合内的离线加权 SFT，当前没有 learner rollout 迭代。[RAML 原文](https://arxiv.org/abs/1609.00150) · [DAgger 原文](https://proceedings.mlr.press/v15/ross11a.html)

本地直接先例包括 P19 的合法端点损失、P246 I13 全位置合法归一化，P36/P37 的 C2 教师蒸馏及 P147 N09 的搜索教师缺失。P115/P116 的 D4 作为质量及多样性系统选择保留，未包装为新训练目标。旧 I18 由于缺独立双属性生成标签和足够严格的 teacher/evaluation 分离而不能作物理确认。本轮允许在固定代理范围复用 24 个身份闭合的候选池，模型代码仍使用原 MatterGPT 接口。[MatterGPT](https://arxiv.org/abs/2408.07608) · [SLICES 作者仓库](https://github.com/xiaohang007/SLICES)

当前检查只支持对方法类型和实际前置证据的定位，不给“领域最先”的结论。
