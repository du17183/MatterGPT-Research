# 20 项结果

## I01 U-MFAR 多保真不确定性校准 · INCONCLUSIVE

288 个原始 CIF 的 SHA、MP ID 与源表双值逐个相符。192 拟合、96 验证、0 失败。线性、Huber、MLP、加权均未达到双轴 +10% 改善门。外部 WBM 只可核查形成能。

参考结构能做校准。生成域同结构的独立双标签和概率训练尚无本轮证据。

[逐项裁决](../I01_umfar/GO_STOP_Decision.md)

## I02 区间条件生成 · INCONCLUSIVE

完成本轮明确列出的实测机制、历史复算或资产核验。

支持跨度和采样偏差在机制层，尚未验证变量宽度的条件响应和固定窗生成。

[逐项裁决](../I02_interval_conditioning/GO_STOP_Decision.md)

## I03 GCO 双属性梯度冲突 · INCONCLUSIVE

完成本轮明确列出的实测机制、历史复算或资产核验。

真实标签存在，需构造带缺失条件训练的两个真实任务或额外属性头，组成线性探针不可外推。

[逐项裁决](../I03_gradient_conflict/GO_STOP_Decision.md)

## I04 鲁棒伪标签 · INCONCLUSIVE

参考晶体上 Huber 的两轴区间跨零，加权校准两轴更差。生成域跨折可靠性及用于生成训练的权重未建立。

现有正样本校准不构成生成域跨折权重证据。需避免模型预测自己标签造成闭环。

[逐项裁决](../I04_robust_pseudo/GO_STOP_Decision.md)

## I05 属性支持度课程 · INCONCLUSIVE

完成本轮明确列出的实测机制、历史复算或资产核验。

真实支持与带隙严重相关。逆频率有效样本量偏小。区分两种混杂后才有训练问题。

[逐项裁决](../I05_support_curriculum/GO_STOP_Decision.md)

## I06 条件 HyperNetwork Adapter · INCONCLUSIVE

额外从 16 个真实前缀读出冻结隐藏状态，验证真实低秩权重调制。固定隐藏状态切换条件会改变残差，零读出逐位等价。

真实冻结 logits 上测试四个输入，尚无权重调制版本的自由生成和性能评估。

[逐项裁决](../I06_conditional_adapter/GO_STOP_Decision.md)

## I07 反事实条件一致性 · INCONCLUSIVE

完成本轮明确列出的实测机制、历史复算或资产核验。

窗口代数正确与真实条件敏感是不同命题。缺独立自由生成标签，P146 原线保留。

[逐项裁决](../I07_counterfactual_consistency/GO_STOP_Decision.md)

## I08 Token 性质信用分配 · DATA_BLOCKED

完成本轮明确列出的实测机制、历史复算或资产核验。

实际历史动作数据没有独立双属性反事实标签，不能从结构成功反推性质信号。

[逐项裁决](../I08_token_credit_assignment/GO_STOP_Decision.md)

## I09 等价表示边际似然 · STOP

P62 单 Seed 有正信号。P63 三 Seed 的软、硬与固定视图对照没有建立软边际贡献，P105 全轨道方案缺提议覆盖保证。

有限两视图重放也出现单视图独占权重。未实现完整轨道提议或重复训练。

[逐项裁决](../I09_equivalence_marginal/GO_STOP_Decision.md)

## I10 严格前缀多视图一致性 · INCONCLUSIVE

完整边倒序的非 EOS 严格同状态实验验证了分布漂移。P110 同条件自由生成主要覆盖闭合，未测本轮新非 EOS 前缀的端点质量。

非 EOS 新脉冲只确认分布漂移。无需从新 logits 再宣布边际似然或一致性生成收益。

[逐项裁决](../I10_multiview_consistency/GO_STOP_Decision.md)

## I11 SLICES 无标签自监督预训练 · STOP

完成本轮明确列出的实测机制、历史复算或资产核验。

无需按新名称重复同事件目标。训练数据不漏标签也不代表预训练增强自由生成。

[逐项裁决](../I11_self_supervised_pretraining/GO_STOP_Decision.md)

## I12 C2 状态感知主头 · STOP

合理唯一率 +0.00 pp，目标配对 95% CI [+0.00, +0.00] pp。

本轮只实现主头残差，未试更宽深层状态 Transformer。只允许按端点门给结论。

[逐项裁决](../I12_c2_state_transformer/GO_STOP_Decision.md)

## I13 全位置 C2 归一化似然 · STOP

合理唯一率 +3.12 pp，目标配对 95% CI [+0.00, +6.25] pp。 形成能代理命中 -10.42 pp；合法 NLL 和完整 NLL 分别核对。

只要目标不合法必须停，不允许漏算。观察 legal NLL 和完整 NLL 不能取代自由生成。

[逐项裁决](../I13_constraint_normalized_likelihood/GO_STOP_Decision.md)

## I14 约束难度课程 · INCONCLUSIVE

完成本轮明确列出的实测机制、历史复算或资产核验。

仅证明当前特征与长度非完全重合，未证明新调度能优于旧课程。

[逐项裁决](../I14_constraint_curriculum/GO_STOP_Decision.md)

## I15 有证书的自主合法前缀训练 · DATA_BLOCKED

对历史自然生成的首个完整合法边，用真实原序 Token 完全匹配且原双窗兼容作后缀见证；稀疏匹配是当前实现限制。

当前能核查的同 Token 见证极稀疏，完整图轨道后缀搜索及足够合格双属性监督未建立。

[逐项裁决](../I15_onpolicy_prefix/GO_STOP_Decision.md)

## I16 周期图不变量辅助监督 · STOP

合理唯一率 +5.21 pp，目标配对 95% CI [+0.00, +10.42] pp。 辅助任务读数和端点分别记录。使用已见 Discovery，属于探索性。

图标注稳定且资产可用，未来标签绝不进入采样输入。尚缺等计算自由生成。

[逐项裁决](../I16_graph_invariant/GO_STOP_Decision.md)

## I17 语义阶段属性调制 · INCONCLUSIVE

完成本轮明确列出的实测机制、历史复算或资产核验。

真实阶段因果可计算，属性阶段路由与普通位置调制尚未做端点比较。

[逐项裁决](../I17_semantic_phase/GO_STOP_Decision.md)

## I18 固定候选预算教师蒸馏 · DATA_BLOCKED

P115/P116 冻结 D4 验证和新 B1 池 D2/D4 同池选择均有真实端点。教师蒸馏仍缺与任务匹配的生成双标签和独立去偏评价。

有 D4 教师池，无所选与未选的同结构独立双标签，以及无重叠的教师与评价队列。

[逐项裁决](../I18_teacher_distillation/GO_STOP_Decision.md)

## I19 序列级最小风险 · STOP

重算 226 个真实混合池的终态风险；旧 P32 同机制对照未通过，本轮没有重复风险训练。

历史证据覆盖冻结风险和预算。新属性风险如无独立端点监督需另有依据。

[逐项裁决](../I19_sequence_risk/GO_STOP_Decision.md)

## I20 C2 感知精确投机解码 · STOP

P33 端到端合理唯一/min 为同引擎基线 0.860 倍，Token/s 为 1.258 倍。精确分布复核不改变部署裁决。

新 CPU 只能验证概率等价。旧端到端不通过，未重复 GPU 基准。

[逐项裁决](../I20_speculative_decoding/GO_STOP_Decision.md)
