# I11 原论文与代码

- [T5](https://arxiv.org/abs/1910.10683)。文本到文本训练及 span corruption。 作者代码入口 https://github.com/google-research/text-to-text-transfer-transformer 已核查。 访问日期 2026-12-06。
- [BART](https://arxiv.org/abs/1910.13461)。噪声到完整序列重建，不特定周期拓扑。 作者代码入口 https://github.com/facebookresearch/fairseq 已核查。 访问日期 2026-12-06。
- [GraphMAE](https://arxiv.org/abs/2205.10803)。掩码图特征的重建，作为不泄漏图监督对照。 作者代码入口 https://github.com/THUDM/GraphMAE 已核查。 访问日期 2026-12-06。

P27 用无标签预训与条件迁移未放行，P44 已直接尝试完整事件去噪并实测端点。

历史裁决。**三个训练臂全部执行完，只有一个训练 Seed。** C2 合理唯一为 M0 103/128, M1 101/128, M2 104/128。恢复 NLL 门为 PASS，统一条件真实前缀的 NLL 门为 FAIL。两个比较中所有保护条件同时通过才可放行。完整的配对区间以预注册标准解释。 〔@PROJECT_ROOT@/experiments/P44_grammar_aware_event_denoising/reports/P44_decision.md:3〕

有界查新用于确认直接近邻。不能据此声称领域首次。
