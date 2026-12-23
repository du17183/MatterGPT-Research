# I01 历史工程与数据核对

- [原生 SLICES v4.0.2 构造与 Stage 2](../../../repositories/SLICES-v4.0.2/src/slices/core.py#L1857) 来源 HEAD 94ef8e079b69c37138159805e3c701b8df87a5d7。Stage 1 以 GFN-FF 推导的目标缩放标准放置，Stage 2 使用几何残差与有界 L-BFGS-B，Stage 3 才进具体 MLIP。I01 不读取 Stage 2 或 Stage 3 作特征。
- [AMFR old stage12.py](../../../../experiments/20261120_compute-1_pgcd_amfr_p0/amfr/src/stage12.py#L125) 保存同一次请求的 Stage 1、Stage 2、参考 CIF，本轮以 ID、逐项参考 CIF 字典、元素序列和 P10 整数等价证书核对。500 条保留，495 条注册，3 个参考晶胞节点多重集与输入不一致，2 个未到达 Stage 1/2 交接。
- [P6 解析求解器](../../../../experiments/20261121_compute-1_sli2cry_p6/src/paired_optimize.py#L151) 与 I01 存档共源 48 个请求。做端点比较前对 Stage 1 与 Stage 2 结构字典双 SHA 比较，P6 的 B2 表示本研究的解析 L-BFGS-B 正面对照。旧解析优化与 I01 网络延时不能跨设备/阶段直接作倍率。
- [M3GNet / MatterSim 检查口径](../../P120_periodic_geometry_feasibility/P120_Historical_Implementation_Audit.md) 已核对。当前本地源码 [relax_backends.py](../../../repositories/SLICES-v4.0.2/src/slices/relax_backends.py) 的默认自动解析为 NequIP S+L，m3gnet 名义会报错；AMFR 存档 Stage 3 依据该实验的锁定权重。MatterSim 属之前独立评价范围，本实验无新势函数推理，不产生 DFT 数据。
- 在 P120 的 E1/E3 回归核查及当前项目中的工程、训练和权重清单复核后，未认证先前同名模型的权重和训练口径。历史 P10 E1/E3 是等价层命名。本轮用从零训练的同容量直接回归代替该对照，结果保持新命名，不附会历史 E1/E3。
- 由 [P120 逐条 roster](../../P120_periodic_geometry_feasibility/data/roster.csv)、[配对 CSV](../../P120_periodic_geometry_feasibility/data/e2_geometry_pairs.csv) 独立重计，25,225 条绑定真实标签、21 个完整条件自然多几何组、3 个持出组，与历史报告一致。P121 十个独立 JSON 裁决均 STOP 或 STOP_AS_SOLE_LOSS。已有少量正向诊断不可当作可部署重建改进。

## 已 STOP 方法的重叠

[P17 Cross-Attention/Gate](../../P17_cross_attention/reports/P17_decision.md) 用属性条件改自回归生成主干，联合属性门未过。本轮无属性 Gate。 [P18 Graph Bias](../../P18_graph_attention_cpu/reports/P18_decision.md) 针对因果 SLICES 下一 Token 和 C2 端点，硬图注入形式已有重叠；本轮图可完整观测，比较同初始几何下的连续误差。 [P19 合法集合损失](../../P19_legal_endpoint_loss/reports/P19_decision.md) 对合法端点 CE，本轮无合法集合训练损失。 [P20 多视图](../../P20_multiview_contrastive_cpu/reports/P20_decision.md) 与 [P27 预训练](../../P27_pretrain_transfer/reports/P27_decision.md) 的作用对象和许可分开，I01 从零训练，全局等价视图仅做测试。 [P28 FUDGE/MBR](../../P28_fudge_mbr/reports/P28_decision.md) 属候选排序和前缀风险，不参与 I01。 [P103](../../P103_equivalence_rollout_transformer/reports/P103_final_decision.md) 的表示一致性证据不当成连续几何收益。

来源 SHA、两个分母及不入组理由见 [admission_summary.json](data/admission_summary.json) 和 [逐请求账本](data/admission.csv)。
