# I06 原论文与代码

- [HyperNetworks](https://arxiv.org/abs/1609.09106)。使用小网络生成另一模型的权重。 代码 未核实。 访问日期 2026-12-06。
- [LoRA](https://arxiv.org/abs/2106.09685)。冻结基座低秩可训练更新，等参数控制。 作者代码入口 https://github.com/microsoft/LoRA 已核查。 访问日期 2026-12-06。
- [FiLM](https://arxiv.org/abs/1709.07871)。条件化逐特征仿射调制。 代码 未核实。 访问日期 2026-12-06。

P79/P80 的固定低秩 LoRA 不随属性改变 W。P17 Cross-Attention 是外部属性路由，不等同输入条件化低秩矩阵。

历史裁决。**STOP**。同数据的严格库外合理唯一率平均差 +4.27 pp，2/3 组为正。相对 Full100 的 ALIGNN 联合产出平均差 -6.13 pp，训练组 95% CI [-10.91, -1.36]。非劣效合同未通过。 〔@PROJECT_ROOT@/experiments/P80_lora_k2_low_resource_replication/README.md:3〕

有界查新用于确认直接近邻。不能据此声称领域首次。
