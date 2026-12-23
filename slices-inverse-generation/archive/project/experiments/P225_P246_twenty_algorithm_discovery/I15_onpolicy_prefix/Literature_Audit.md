# I15 原论文与代码

- [DAgger](https://proceedings.mlr.press/v15/ross11a.html)。在学生诱导状态尊重教师标注与交互数据支撑。 代码 未核实。 访问日期 2026-12-06。
- [Scheduled Sampling](https://arxiv.org/abs/1506.03099)。把模型输出喂回作未来前缀，必须区分真实后缀能否对齐。 代码 未核实。 访问日期 2026-12-06。
- [Professor Forcing](https://arxiv.org/abs/1610.09038)。缩小自由回馈和 teacher forcing 的状态差。 代码 未核实。 访问日期 2026-12-06。

旧 P37 教师在学生前缀上提供软标签。这里要求后缀来自同一真实材料，证书比教师分布更严格。

历史裁决。**STOP_AFTER_PILOT。** 这是 Seed 42 单次 Pilot，在每臂、每种解码 128 请求上作出的放行判断。CPU、同前缀监督和冻结教师合同通过。以等监督 Token、等更新的 K4 对比 K1–K3，并计在线前向和抽样成本。正式三 Seed 资格为 FAIL。三 Seed 正式实验、K5 及 Prefix-only 均未启动。 〔@PROJECT_ROOT@/experiments/P37_on_policy_distillation/reports/P37_decision.md:3〕

有界查新用于确认直接近邻。不能据此声称领域首次。
