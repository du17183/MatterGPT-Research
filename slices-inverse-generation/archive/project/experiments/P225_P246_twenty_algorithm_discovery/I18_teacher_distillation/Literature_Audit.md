# I18 原论文与代码

- [Distilling the Knowledge in a Neural Network](https://arxiv.org/abs/1503.02531)。软标签蒸馏的经典基础。 代码 未核实。 访问日期 2026-12-06。
- [Sequence-Level Knowledge Distillation](https://aclanthology.org/D16-1139/)。教师产出序列作监督，和固定 K D4 的区别在选择目标。 代码 未核实。 访问日期 2026-12-06。
- [MiniLLM](https://arxiv.org/abs/2306.08543)。生成模型在线蒸馏与反向 KL。 代码 未核实。 访问日期 2026-12-06。

P36/P37 已测约束教师；D4 教师是质量与多样性筛选，比单纯约束合法性不同。P153 N09 已考核搜索蒸馏风险。

历史裁决。**STOP_AFTER_PILOT。** 形成能单训练 seed 42，完整 K0–K4 对照。以 96 请求和 24 验证条件组的配对结果判定。Hard KD FAIL，Soft KD FAIL，替代直接 C2 FAIL。 〔@PROJECT_ROOT@/experiments/P36_constrained_decoding_distillation/reports/P36_decision.md:3〕

有界查新用于确认直接近邻。不能据此声称领域首次。
