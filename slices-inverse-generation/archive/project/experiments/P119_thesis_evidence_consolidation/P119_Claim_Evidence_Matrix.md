# 主张与证据

| 可写主张 | 可核查证据 | 用语范围 |
| --- | --- | --- |
| C2 提高合理结构产出 | P16 配对 +47.7 pp；P115 固定组成 +16.59 pp；P116 外部正式 GO。候选合理 CIF C2−C0 +20.67 [+16.93, +24.61] pp。C2 同池 D4−D2 指纹距离 +0.0509 [+0.0423, +0.06]。 | 正式只对完整 C2。合理结构为后端定义，三历史训练权重 |
| C2 的组成步骤有实测证据 | P16 C1、N1、N2、词法状态组合；[P118_C2_Ablation_Audit](@PROJECT_ROOT@/experiments/P118_ablation_complexity/P118_C2_Ablation_Audit.md) | EOS 及节点上限有各自对照；闭合预算和动态引用的孤立效应仍未辨识 |
| D4 改善同组成多样性 | P111 同池 +47.27% 距离，P115 C2 池 +78.79%；P116 外部正式 GO。候选合理 CIF C2−C0 +20.67 [+16.93, +24.61] pp。C2 同池 D4−D2 指纹距离 +0.0509 [+0.0423, +0.06]。 | 报等候选数、多样性、E3 和负对照；不能当成生成分布提升 |
| D4 保留代理质量 | P111/P115 同时下界相对预设 −2 pp；P116 见 [P116_GO_STOP_Decision](@PROJECT_ROOT@/experiments/P116_independent_target_generalization/reports/P116_GO_STOP_Decision.md) | 仅合理 CIF、形成能/参考带隙/联合代理，说明回退和独立势处理 |
| MLE+C2+D4 完整系统有效 | P115 原合同 GO；[P116_GO_STOP_Decision](@PROJECT_ROOT@/experiments/P116_independent_target_generalization/reports/P116_GO_STOP_Decision.md) | C2 提高候选池可用性；D4 在相同池中重选。两项主效应支持串接。P116 几何交互 +0.01214 [+0.006235, +0.01858]，Holm p=0.000300。P115 未确认同指标的交互。交互限于实测几何指标和该队列 |
| D4 的独立势结果 | [P117_GO_STOP_Decision](@PROJECT_ROOT@/experiments/P117_independent_physical_quality/P117_GO_STOP_Decision.md)。分层 40 个 CIF，同组成 12 对，双收敛 6 对，弛豫后仍区分 6 对。DFT 单点 3 个作业，最高预设级完整 0 对，判定 BLOCKED。双收敛对子中 D4 终态能量较高 6/6，平均差 +0.0933 eV/atom、描述性 95% CI [0.04755487375789194, 0.16146098242865628]。D2/D4 收敛数 9/6（各固定分母 12）。 | 限实际样本和势函数。DFT 排名、真实相稳定性及推广保持缺口 |
| D4 可用于 PRA-MLE 池 | P113/P115 跨池复验，距离差 +0.04457 [0.03101,0.06001] | 支持选择器可跨基座；不能将收益都归于 PRA 或三者协同 |
| K2 改善部分未筛池指标 | P114 +2.32 pp，三训练 seed CI [+0.12,+4.52]；训练 CUDA 更新耗时 +6.69% | 等更新和主标签证据。最终端点收益与等时优势未确认 |
| D4 单组件归因 | [P118_D4_Ablation_Audit](@PROJECT_ROOT@/experiments/P118_ablation_complexity/P118_D4_Ablation_Audit.md)，固定池 1392 | 随机选择重放和新池非独立；探索性附录 |
| B2 降低工程开销和延迟 | P109 B0/B2 25.810→20.925s，P95 24.442→19.206s；合理唯一 98.959→103.113/min | 单卡特定负载端到端数据，工程成果 |
| REVA/Grouped Prefix Drift | P112 的独立自由生成门未过、P110 正式 STOP | 边序可改变 logits，训练收益未证。P109 与 P110 不合并科学统计 |

[已封存的原始结果与评估合同](P119_Experiment_Registry.md)
