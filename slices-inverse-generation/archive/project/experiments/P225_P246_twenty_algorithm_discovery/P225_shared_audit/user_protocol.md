# P225–P246：MatterGPT 20 项计算机算法创新探索专项

## 一、总体研究目标

项目根目录：

@PROJECT_ROOT@/

研究对象：

MatterGPT + SLICES + Transformer + C2。

硕士论文方向：

《基于深度学习的材料逆向生成研究》。

已经确定的第一创新点：

**C2：基于动态周期拓扑状态的自回归约束解码算法。**

第二创新点尚未确定。

本轮需要对 20 个计算机相关算法方向进行系统探索。

最终目标：

从 20 个候选方向中，找到至少一个同时满足以下条件的算法：

1. 真正修改 MatterGPT 的网络结构、训练目标、条件建模或自回归生成机制。
2. 相比当前 MatterGPT+C2 强基线具有独立算法增量。
3. 在相同训练预算或推理预算下具有实际生成收益。
4. 能够利用现有 SLICES 数据和属性数据进行验证。
5. 能够形成明确的计算机科学方法学贡献。
6. 具备足够的原创性和论文可解释性。

本轮不是文献调研任务，而是实际算法探索任务。

要求：

- 20 个方向全部完成初步审计。
- 20 个方向全部完成数据和实现可行性判断。
- 具备条件的方向完成真实 CPU 或 GPU Pilot。
- 不能因为某一个方向 STOP 就停止整个项目。
- 有希望的方向进入公平对照。
- 最终筛选 2–3 个最有价值的方向进行独立确认。

**最终必须生成完整研究报告，不能只输出实验计划。**

---

# 二、历史成果与冻结要求

首先完整读取 P0–P224 已有实验成果。

重点目录：

- P115–P119：C2+D4 正式系统验证。
- P120–P134：Transformer 和周期图算法探索。
- P135–P145：D4 增强和属性学习探索。
- P146：MatterGPT 学习能力诊断。
- P147–P158：下一代算法发现和周期事件编码。
- P159：PEAR-Transformer 研究。
- P160–P173：图算法与计算机科学方向探索。
- P174–P190：周期图离散扩散和节点覆盖研究。
- P191–P199：条件离散扩散和属性控制。
- P200–P205：自由组成生成与下游反馈研究。
- P206–P210：联合属性概率预测。
- P211–P215：目标窗口重标注。
- P216–P220：AR-Fixed-K2。
- P220–P224：论文路线收敛。

实际目录以服务器存在的文件为准。

重点读取：

1. 每项实验的最终裁决。
2. 真实源码。
3. 训练配置。
4. 模型权重。
5. 数据划分。
6. 训练曲线。
7. 自由生成结果。
8. 配对统计。
9. 失败案例。
10. SHA256 清单。

不要仅根据历史聊天记录判断实验结论。

## 2.1 冻结第一创新点

C2 保持冻结。

C2 核心包括：

- 动态周期拓扑状态。
- 合法端点引用。
- 周期边闭合约束。
- EOS 约束。
- 剩余节点预算。
- 原生 SLICES 合法性。

本轮允许研究如何将 C2 状态加入 Transformer 训练，但不能修改原始 C2 算法。

D4 保留为系统候选选择模块。

不将普通 MaxMin 直接包装为第二创新点。

## 2.2 冻结历史失败方向

以下当前实现不重新开启：

- GF-Diff。
- PMD 周期分组噪声。
- NCD-Diff 节点覆盖。
- DCSG 原始成功率预测和重加权。
- DDCG 联合概率重加权。
- PARL 原始目标窗口重标注。
- AR-Fixed-K2 当前自回归迁移版本。

如果本轮某个新方向与这些历史方法存在实质相同的机制，必须引用历史结果，避免重复实验。

## 2.3 数据资产

优先使用：

- 认证 SLICES 结构。
- 原始 MatterGPT 训练数据。
- 有 DFT 属性的结构。
- ALIGNN 代理属性。
- 已认证等价 SLICES 表示。
- 历史生成轨迹。
- C2 状态回放。
- 失败和成功的自回归前缀。

不得直接假设所有历史数据均可用。

先检查真实数量、来源和标签协议。

P146 封存的 160 个 Final 组成继续封存。

旧测试集一旦用于新算法开发，就不再具备独立确认资格。

---

# 三、统一实验协议

这是整个项目最重要的要求。

20 个方向必须尽可能使用相同的实验基础。

## 3.1 基础模型

统一使用冻结 MatterGPT Checkpoint 作为初始权重。

统一使用原始 SLICES Tokenizer。

统一使用原始 C2。

统一使用相同的：

- 训练集。
- 验证集。
- 独立测试集。
- 优化器。
- 基础学习率。
- 训练 Token 曝光。
- 参数更新范围。
- 训练预算。

新增模块需要记录参数量。

## 3.2 数据划分

建立四个集合：

Train。

Validation。

Discovery Test。

Independent Confirmation。

按结构等价类和组成分组，避免同一个晶体的不同 SLICES 表示进入不同集合造成泄漏。

对于属性实验，另外建立目标属性留出划分。

所有划分生成：

- manifest。
- 结构身份。
- 组成身份。
- 标签来源。
- SHA256。

P146 Final 保持封存。

## 3.3 统一强基线

至少保留：

B0：原始 MatterGPT。

B1：MatterGPT+C2。

B2：MatterGPT+C2+D4。

B3：等训练预算普通 MLE 续训。

B4：等参数量普通 Transformer 修改。

B5：等计算预算的普通推理方法。

如果某项研究不涉及 D4，D4 不强制参与主算法对照，但完整系统评价需要单独报告。

## 3.4 统一评价指标

结构质量：

- SLICES 合法率。
- C2 通过率。
- 合理 CIF 率。
- 合理唯一 CIF 率。
- 结构等价重复率。
- 同组成结构距离。
- Novelty。

属性控制：

- 形成能 MAE。
- 带隙 MAE。
- 形成能命中率。
- 带隙命中率。
- 联合属性命中率。
- 合格唯一 CIF 率。
- 属性响应斜率。
- 目标置乱敏感性。

效率：

- Token 吞吐。
- 请求延迟。
- P95。
- 模型前向次数。
- GPU·h。
- P96 重建成本。
- 端到端合格唯一 CIF/min。

不能只报告训练 Loss。

## 3.5 实际收益门槛

正式实验开始前，为每个方向选择一个主要终点。

建议：

- 合理唯一 CIF 率提升至少 3pp。
- 或联合属性命中率提升至少 3pp。
- 或在质量非劣条件下端到端合格唯一 CIF 吞吐提高至少 10%。
- 或属性 MAE 相对降低至少 10%。

不同方向可以选择不同主要终点，但必须提前锁定。

质量护栏：

- 合理 CIF 率下降不超过 2pp。
- 合理唯一率下降不超过 2pp。
- 同组成结构距离下降不超过 5%。
- 非目标属性命中率下降不超过 2pp。

这些是建议初始门槛，应结合历史配对方差在 Pilot 前冻结。

## 3.6 统计要求

以独立组成或属性目标作为主要配对单位。

报告：

- 配对效应。
- 95% CI。
- 多重比较校正。
- Win/Tie/Loss。
- 每个训练 Seed。
- 每个目标的原始结果。

不能把同一个目标下的多个候选当成独立训练样本。

单 Seed 只能作为发现性 Pilot。

最终候选原则上需要三个独立训练 Seed。

---

# 四、第一类：Transformer 训练算法（方向 1–6）

## I01：U-MFAR 不确定性感知多保真条件生成

研究问题：

如何利用数量较多的 ALIGNN 代理属性和数量较少的 DFT 高保真属性，提高 MatterGPT 的双属性条件生成能力？

算法：

1. 建立 DFT—ALIGNN 配对数据。
2. 学习高低保真属性之间的系统误差。
3. 预测高保真属性概率分布。
4. 将不确定性传播至 Transformer 条件训练。
5. 对代理监督进行概率边缘化或不确定性加权。

候选目标：

\[
q_\phi(y_H\mid y_L,c)
\]

\[
L=L_{\mathrm{DFT}}+\lambda L_{\mathrm{MF}}
\]

强对照：

- 原始 DFT MLE。
- ALIGNN 点伪标签 MLE。
- 线性偏差校准。
- MLP 校准。
- 异方差回归。
- 联合概率边缘化训练。

预期收益：

改善双属性控制，降低代理标签噪声影响。

停止条件：

配对数据不足、校准无效或真实生成收益不成立。

## I02：Interval-Conditioned Generation 区间条件生成

研究问题：

如何让 MatterGPT 学习满足属性容差区间的晶体分布，而不只是拟合单个属性点？

条件：

\[
y=[E_{\min},E_{\max},B_{\min},B_{\max}]
\]

研究：

- 区间 Embedding。
- 区间边界条件编码。
- 点条件与区间条件混合训练。
- 区间边界感知损失。

强对照：

- 原始点条件 MLE。
- 普通随机条件扰动。
- PARL 单点重标注。
- 固定区间条件。
- 学习型区间编码。

预期收益：

提高双属性联合命中率。

必须避免扩大容差制造收益。

## I03：GCO 双属性梯度冲突优化

研究问题：

形成能和带隙两个任务的梯度是否存在冲突，以及如何减少冲突对 Transformer 共享参数的损害？

首先计算：

\[
\cos(g_E,g_B)=
\frac{g_E^\top g_B}{\|g_E\|\|g_B\|}
\]

对照：

- 普通联合 MLE。
- 固定任务权重。
- GradNorm。
- PCGrad。
- 其他适用的多任务梯度方法。

新增候选：

针对自回归 Token 位置的动态任务权重或梯度冲突调节。

预期收益：

改善双属性同时控制。

如果数据不足以形成独立属性监督，标记 DATA_BLOCKED。

## I04：Robust-Pseudo 鲁棒伪标签学习

研究问题：

如何减少 ALIGNN 预测误差对 MatterGPT 属性条件训练的影响？

研究：

- 异方差加权损失。
- 鲁棒回归损失。
- 置信度截断。
- 交叉拟合伪标签。
- 分布鲁棒训练。

对照：

普通伪标签 MLE。

偏差校准 MLE。

不确定性加权。

鲁棒损失。

预期收益：

增加代理数据利用率，同时避免生成质量下降。

与 I01 区分：

I01 重点是高低保真概率分布边缘化。

I04 重点是噪声监督的鲁棒优化。

## I05：Support-Curriculum 目标支持度课程学习

研究问题：

属性训练数据分布不均衡，如何安排 Transformer 学习不同属性区域？

根据训练支持度划分：

- 高支持区域。
- 中支持区域。
- 低支持区域。
- 边界区域。
- 无支持区域。

研究：

- 固定均匀采样。
- 逆频率采样。
- 固定课程学习。
- 支持度感知课程。
- 不确定性与支持度联合课程。

预期收益：

改善低支持属性区域的条件生成。

不能将无数据支持的区域当作普通训练失败。

## I06：Conditional Gradient Adapter 条件 HyperNetwork

研究问题：

不同属性条件是否需要不同的 Transformer 参数调制？

使用小型 HyperNetwork，根据形成能和带隙条件产生：

\[
\Delta W_E,\Delta W_B
\]

对照：

- 原始 MatterGPT。
- 普通 LoRA。
- 属性独立 Adapter。
- 共享 Adapter。
- HyperNetwork 条件调制。

预期收益：

改善属性之间的干扰，并控制微调成本。

---

# 五、第二类：条件表示与序列学习（方向 7–11）

## I07：Counterfactual Condition Consistency 反事实条件一致性

研究问题：

同一晶体的实际属性与目标属性变化时，MatterGPT 是否能够学习合理的条件响应？

研究：

- 合法目标条件配对。
- 兼容目标窗口。
- 条件变化下的序列分布。
- 反事实条件一致性损失。

强对照：

普通 MLE。

普通条件扰动。

PARL。

反事实响应损失。

预期收益：

提高模型对形成能和带隙条件的真实利用程度。

禁止构造与实际属性明显不兼容的伪条件对。

## I08：Token-level Property Credit Assignment 属性 Token 贡献分配

研究问题：

SLICES 不同语义 Token 对最终属性的影响是否不同？

研究：

- 节点声明 Token。
- 周期边 Token。
- 端点引用 Token。
- 周期闭合 Token。

通过受控扰动、反事实结构和可认证样本估计属性敏感性。

研究 Token 级属性训练权重：

\[
L=\sum_t w_t^E L_t^E+w_t^B L_t^B
\]

强对照：

- 普通 MLE。
- 按 Token 类型固定加权。
- 随机 Token 加权。
- 基于属性敏感性的动态加权。

不能把 Attention 权重直接解释为因果贡献。

预期收益：

提高有限属性监督下的有效学习效率。

## I09：Equivalence-Marginalized Training 等价表示边缘似然

研究问题：

同一周期晶体存在多个等价 SLICES 表示时，模型是否过度依赖某个任意序列化形式？

定义等价表示集合：

\[
\mathcal E(G)
\]

研究：

\[
L_{\mathrm{eq}}=
-\log\sum_{x\in\mathcal E(G)}
p_\theta(x\mid y)
\]

对照：

- 原始单表示 MLE。
- 随机等价视图增强。
- 多视图最大似然。
- 等价类边缘似然。
- 重要性采样近似边缘似然。

必须使用认证的等价结构。

预期收益：

改善结构泛化和训练数据利用率。

重点核查历史随机等价视图增强结果，不能重复已有方法。

## I10：SLICES Multi-view Consistency 多视图一致性

研究问题：

不同等价 SLICES 表示能否让 Transformer 学到稳定的周期图语义？

研究：

- 多视图隐状态一致性。
- 语义事件表示一致性。
- 等价视图预测一致性。
- 跨视图下一事件分布一致性。

对照：

普通数据增强。

普通 MLE。

I09 等价边缘似然。

一致性损失。

不能直接对 Token 位置不对齐的不同序列做逐位 KL。

必须建立合法的语义事件对齐。

预期收益：

减少对具体序列化顺序的依赖。

## I11：Self-Supervised SLICES Pretraining 无标签自监督预训练

研究问题：

如何利用大量无双属性标签的 SLICES 结构提升 MatterGPT？

研究：

- 继续 AR 预训练。
- Span Corruption。
- 周期边片段恢复。
- 结构事件恢复。
- 等价视图跨视图预测。

对照：

- 原始冻结 MatterGPT。
- 等 FLOPs 的普通 AR 继续训练。
- AR + Span。
- AR + 周期事件恢复。
- 多任务自监督预训练。

预期收益：

改善结构表示和少量属性数据下的泛化能力。

必须控制总 Token 曝光和训练 FLOPs。

---

# 六、第三类：C2 与 Transformer 联合建模（方向 12–16）

这是本轮最值得重点投入的计算机算法方向。

## I12：C2-State Transformer 约束状态感知网络

研究问题：

目前 C2 只在推理时过滤非法 Token，MatterGPT 本身是否应该学习动态周期拓扑状态？

将 C2 状态加入 Transformer：

\[
p_\theta(x_t\mid x_{<t},y,s_t)
\]

状态包括：

- 已声明节点。
- 已完成端点引用。
- 当前周期边。
- 剩余闭合预算。
- 合法 Token 集合摘要。
- EOS 是否允许。

研究：

- State Embedding。
- Gated Residual。
- 状态条件注意力。
- 状态与属性联合编码。

对照：

原始 MatterGPT+C2。

状态 Embedding。

门控状态融合。

等参数量普通 Adapter。

预期收益：

提高合法 Token 的预测概率，减少 C2 拒绝的候选概率质量。

推理时继续使用原始 C2。

## I13：Constraint-Normalized Likelihood 约束归一化训练

研究问题：

训练时使用完整 Token 词表，推理时 C2 只允许合法 Token，是否存在训练—推理分布不一致？

定义合法集合：

\[
A(s_t)
\]

训练时在合法 Token 集合内归一化：

\[
p_\theta^C(x_t)=
\frac{\exp(z_{x_t})}
{\sum_{v\in A(s_t)}\exp(z_v)}
\]

损失：

\[
L_C=-\sum_t\log p_\theta^C(x_t)
\]

对照：

- 普通全词表 MLE+C2。
- 合法集合归一化 MLE。
- 状态感知 Transformer。
- 两者联合。

必须通过真实 C2 状态回放得到合法 Token 集合。

不能人为制造合法集合。

检查目标 Token 是否全部在合法集合中。

预期收益：

提高合法候选的概率分配效率，减少无效提议。

## I14：Constraint-Difficulty Curriculum 约束难度课程学习

研究问题：

C2 的不同状态复杂度差异很大，模型是否需要针对困难状态进行不同的训练曝光？

定义状态难度特征：

- 合法 Token 集合大小。
- 端点引用复杂度。
- 剩余闭合预算。
- 当前节点数量。
- 周期边数量。
- EOS 可行性。

研究：

- 普通均匀训练。
- 固定困难样本过采样。
- 动态难度课程。
- 基于状态复杂度的 Token 权重。

预期收益：

改善复杂周期拓扑状态下的预测能力。

必须与普通难例采样比较。

## I15：On-policy Valid Prefix Training 合法前缀训练

研究问题：

训练时主要使用真实 SLICES 前缀，推理时却会遇到模型自己的生成前缀。

研究：

1. 使用冻结 MatterGPT+C2 生成合法前缀。
2. 认证前缀的 C2 状态。
3. 将生成前缀与真实结构或等价周期图进行匹配。
4. 对能够认证对应关系的前缀建立后续监督。
5. 将合法模型前缀引入训练。

强对照：

- 原始 MLE。
- 等曝光 MLE 续训。
- 普通数据增强。
- 合法前缀训练。

不能把错误前缀与任意真实后缀拼接。

只有能够认证前缀与监督后缀兼容时才构造训练样本。

预期收益：

减少自回归生成中的分布偏移和事件提议耗尽。

## I16：Graph-Invariant Auxiliary Learning 周期图不变量辅助学习

研究问题：

MatterGPT 是否可以通过辅助任务学习 SLICES 序列背后的周期图结构？

增加辅助预测头：

- 节点度数分布。
- 周期边数量。
- 周期秩。
- 连通分量。
- 局部配位统计。
- 多重边统计。

训练：

\[
L=L_{\mathrm{AR}}+\lambda L_{\mathrm{graph}}
\]

对照：

普通 MLE。

普通多任务学习。

周期图不变量辅助学习。

随机结构标签负控。

预期收益：

提高周期拓扑表示能力和合法结构生成能力。

辅助标签只能由真实认证周期图计算。

---

# 七、第四类：条件生成与推理算法（方向 17–20）

## I17：Semantic-Phase Conditioning 语义阶段条件调制

研究问题：

形成能和带隙条件是否需要在不同 SLICES 生成阶段采用不同的融合方式？

阶段：

- 节点声明。
- 周期边生成。
- 端点引用。
- 周期闭合。

研究：

\[
h'_t=h_t+\sum_k w_k(s_t)h_k^{property}
\]

对照：

- 普通统一属性 Embedding。
- 固定 FiLM。
- 普通 Adapter。
- 语义阶段条件调制。

预期收益：

减少不同生成阶段的属性条件干扰。

不能把普通时间步条件调制重新包装为原创。

## I18：Best-of-K Teacher Distillation 多候选教师蒸馏

研究问题：

能否将 D4 或独立 Best-of-K 得到的高质量候选蒸馏回 MatterGPT，使单路径生成获得更好的质量？

研究：

1. 冻结模型生成候选池。
2. 使用 C2、CIF 和属性代理评价。
3. 选择合格候选。
4. 保留必要的多样性。
5. 对 MatterGPT 进行监督微调。

对照：

- 原始 MLE 续训。
- 仅最佳候选微调。
- 多样性保持蒸馏。
- 等曝光随机候选蒸馏。

预期收益：

将候选搜索的收益转化为单路径生成能力。

必须与普通 SFT 和 D4 后排序比较。

## I19：Sequence-Level Minimum-Risk Training 序列级最小风险训练

研究问题：

Token 级 MLE 与最终 CIF 质量之间存在差距，如何直接优化完整序列的生成结果？

定义：

\[
L_{\mathrm{risk}}
=
\mathbb E_{x\sim p_\theta(x\mid y)}
[R(x,y)]
\]

奖励可包含：

- 结构合法性。
- CIF 合理性。
- 形成能误差。
- 带隙误差。
- 唯一性。

研究：

- REINFORCE。
- Minimum Risk Training。
- 自归一化重要性采样。
- 方差降低。
- 混合 MLE 与序列级奖励。

对照：

普通 MLE。

等曝光续训。

奖励加权 MLE。

序列级风险训练。

预期收益：

直接提高最终合格唯一 CIF 产出。

重点防止代理模型奖励过拟合。

## I20：C2-Aware Speculative Decoding 约束感知推测解码

研究问题：

如何利用小型 Draft Transformer 提出 Token，并由 MatterGPT 主模型批量验证，同时满足 C2 约束？

研究：

- Draft Model。
- Target Model。
- KV Cache。
- 合法 Token 集合。
- 批量接受与拒绝。
- C2 状态更新。
- 推测失败回退。

对照：

普通自回归解码。

普通 Speculative Decoding。

C2 约束解码。

C2-Aware Speculative Decoding。

预期收益：

提升模型 Token 吞吐和端到端合格唯一 CIF 吞吐。

必须先做系统性能分析。

如果 CPU CIF 重建已经占据主要耗时，不应继续投入推测解码。

---

# 八、统一探索流程：20 项全部筛选

本轮建立：

P225–P246。

其中：

P225：统一数据和基线审计。

P226–P245：20 个方向逐项实验。

P246：综合报告和最终裁决。

如果这些实验编号已有实际目录，自动寻找下一个未占用编号，禁止覆盖历史成果。

## 8.1 第一阶段：所有方向 CPU 审计

20 个方向全部完成：

- 原始论文查新。
- 历史实验重合检查。
- 源码可行性。
- 数据可用性。
- 算法数学定义。
- 最接近强基线。
- 预期收益。
- 失败风险。
- 最小实验方案。

不能因为方向难实现就直接不分析。

## 8.2 第二阶段：所有方向最小 Pilot

每个方向至少完成一个实际验证：

可以是：

- CPU 正确性测试。
- 梯度检查。
- 真实数据离线回放。
- 小模型训练。
- 冻结 MatterGPT 推理。
- 小规模生成。
- 代理评价。

对于必须训练的方向，允许使用小规模训练预算。

但不能仅通过训练 Loss 下降就判定有收益。

必须至少有一项与最终材料生成相关的指标。

如果某项在数据层面确实无法开展，标记 DATA_BLOCKED，并给出具体缺失的数据。

不能将没有执行的实验标记 STOP。

## 8.3 第三阶段：候选筛选

根据以下指标综合评分：

| 维度 | 权重 |
|---|---:|
| 算法独立性 | 20% |
| 预期生成收益 | 20% |
| 实际 Pilot 结果 | 25% |
| 数据可行性 | 10% |
| 计算成本 | 10% |
| 原创性 | 10% |
| 论文适配性 | 5% |

评分只是筛选辅助，不能代替统计证据。

选择最值得继续的 3–5 个方向。

优先：

- I12 C2-State Transformer。
- I13 Constraint-Normalized Likelihood。
- I09 Equivalence-Marginalized Training。
- I01 U-MFAR。
- I03 GCO。
- I15 On-policy Valid Prefix Training。

但不能预设它们一定优于其他方向。

## 8.4 第四阶段：强对照训练

对筛选出的方向：

使用相同初始 MatterGPT。

相同训练数据。

相同 Token 曝光。

相同参数更新范围。

相同优化器。

相同超参数搜索预算。

相同 Checkpoint 选择规则。

每个方向必须设置至少一个真正能够击败的新方法强基线。

不能只与原始模型比较。

## 8.5 第五阶段：独立确认

最终选择 2–3 个方向。

在未用于模型选择的新组成和新目标上开展独立确认。

建议至少三个独立训练 Seed。

每个目标使用固定候选预算。

所有失败计入分母。

报告：

- 配对效应。
- 95% CI。
- 多重比较校正。
- 质量护栏。
- 计算成本。

如果没有达到预注册收益门槛，必须 STOP。

---

# 九、实验预算与资源控制

建议本轮 GPU 总预算上限：

**32 GPU·h。**

| 阶段 | GPU 上限 |
|---|---:|
| P225 数据和源码审计 | 0 |
| 20 项最小 Pilot | 8 |
| 候选训练 | 12 |
| Top 3 消融和确认 | 12 |
| 合计 | 32 |

这是总上限，不要求用完。

优先使用：

- compute-1。
- compute-2。
- 其他实际空闲的 GPU。

不抢占其他正式项目。

CPU 单独记录：

- CIF 重建时间。
- 结构等价判断。
- 数据准备。
- 梯度计算。
- 约束状态回放。
- CPU worker 数量。
- 内存。

如果需要超过 32 GPU·h：

先完成已批准范围内的实验。

将额外需求标记 BUDGET_LIMITED。

不得为了消耗预算而扩大训练。

不能因为 Pilot 预算不足就将方向错误地判定为 STOP。

---

# 十、原创性查新要求

20 个方向必须分别查阅原始论文、相关开源代码和已有 MatterGPT 实现。

重点包括：

- 多保真学习。
- 区间条件生成。
- PCGrad。
- GradNorm。
- 鲁棒伪标签。
- 课程学习。
- HyperNetwork。
- 反事实一致性。
- Token Credit Assignment。
- Marginal Likelihood。
- Multi-view Consistency。
- 自监督预训练。
- Grammar-Constrained Decoding。
- Constrained Likelihood。
- DAgger。
- Exposure Bias。
- 辅助结构学习。
- 条件调制。
- Knowledge Distillation。
- Minimum Risk Training。
- Speculative Decoding。

必须区分：

1. 已有算法直接应用。
2. 已有算法工程适配。
3. 网络结构改进。
4. 训练目标改进。
5. 概率建模改进。
6. 生成策略改进。
7. 新的约束状态表示。

普通增加 Attention、Gate、Loss、Embedding、Adapter 不自动构成创新。

对于每个方向，必须回答：

- 最接近的三篇工作是什么？
- 它们已经解决了什么？
- 本方法新增什么？
- 新增机制是否可单独消融？
- 是否存在真正的独立收益？
- 计算机专业的贡献体现在哪里？

如果查到实质相同工作，必须及时调整方案。

---

# 十一、最终报告：P246

本轮必须生成最终综合报告。

实验目录：

@PROJECT_ROOT@/experiments/P225_P246_twenty_algorithm_discovery/

如果路径已经存在，选择新的唯一目录，保留旧文件。

子目录：

P225_shared_audit/

I01_umfar/

I02_interval_conditioning/

I03_gradient_conflict/

I04_robust_pseudo/

I05_support_curriculum/

I06_conditional_adapter/

I07_counterfactual_consistency/

I08_token_credit_assignment/

I09_equivalence_marginal/

I10_multiview_consistency/

I11_self_supervised_pretraining/

I12_c2_state_transformer/

I13_constraint_normalized_likelihood/

I14_constraint_curriculum/

I15_onpolicy_prefix/

I16_graph_invariant/

I17_semantic_phase/

I18_teacher_distillation/

I19_sequence_risk/

I20_speculative_decoding/

P246_final_decision/

## 11.1 每个方向必须交付

每个方向生成：

1. Research_Question.md
2. Literature_Audit.md
3. Algorithm_Definition.md
4. Implementation.md
5. Data_Audit.md
6. Baseline_Comparison.csv
7. Pilot_Results.csv
8. Ablation_Results.csv
9. Compute_Cost.md
10. GO_STOP_Decision.md

如果没有执行训练或生成，必须标记 NOT_RUN。

## 11.2 P246 最终交付

必须生成：

1. P246_README.md
2. P246_20_Directions_Comparison.csv
3. P246_20_Directions_Results.md
4. P246_Literature_Novelty_Audit.md
5. P246_Computer_Science_Contribution.md
6. P246_Data_Availability.csv
7. P246_Pilot_Results.csv
8. P246_Strong_Baseline_Comparison.csv
9. P246_Training_Results.csv
10. P246_Independent_Confirmation.csv
11. P246_Compute_Cost_Summary.md
12. P246_Ranking_and_Recommendation.md
13. P246_Claim_Evidence_Matrix.md
14. P246_GO_STOP_Decision.md
15. P246_Thesis_Second_Contribution.md
16. SHA256SUMS

## 11.3 最终 20 项比较表

必须给出完整表格：

| 编号 | 方法 | 算法修改 | 数据可行性 | 实际实验 | 主要收益 | 95% CI | 计算成本 | 原创性 | 最终裁决 |
|---|---|---|---|---|---|---|---|---|---|

每个方向必须有独立结论。

不能只报告最好的几个。

## 11.4 最终推荐

明确推荐：

第一名：最有希望成为第二创新点的方法。

第二名：备选方法。

第三名：如果第一名失败的替代路线。

同时指出：

- 哪些方向有真实生成收益。
- 哪些只有训练 Loss 改善。
- 哪些只有属性预测指标改善。
- 哪些只是工程加速。
- 哪些存在原创性不足。
- 哪些受到数据不足限制。
- 哪些可以与 C2 形成独立论文贡献。

如果 20 项都没有通过，必须如实报告，不得为了满足数量要求硬选一个。

---

# 十二、GO / STOP 裁决标准

PILOT_GO：

完成真实算法实现，有正向生成收益，值得正式确认。

CONDITIONAL_GO：

存在正向机制证据，但缺少足够独立确认。

STOP：

没有独立算法增量，或者未超过公平强基线。

DATA_BLOCKED：

关键训练数据或监督标签不足。

IMPLEMENTATION_BLOCKED：

实现存在数学或工程错误。

BUDGET_LIMITED：

必要训练或确认实验未完成。

INCONCLUSIVE：

现有数据不能判断。

特别注意：

- 没有运行不等于 STOP。
- 训练 Loss 下降不等于生成收益。
- 代理预测改善不等于真实属性改善。
- 单 Seed 正向结果不等于正式确认。
- 共享训练数据的多个模型不等于独立实验。
- 普通后处理不自动等于算法创新。

---

# 十三、立即开始执行

现在开始 P225–P246。

第一步：

审计 MatterGPT、C2、数据和历史成果。

第二步：

20 个方向逐一进行文献查重、源码审计和数据可行性检查。

第三步：

所有方向完成最小 CPU 或 GPU Pilot。

第四步：

筛选 3–5 个具有真实收益空间的候选。

第五步：

对候选执行等训练预算、等 Token 曝光的真实训练对照。

第六步：

完成关键算法消融。

第七步：

选出 Top 3 进行独立目标确认。

第八步：

生成 P246 完整报告，给出所有 20 个方向的 GO/STOP 裁决。

不需要逐项等待人工确认。

某个方向失败时继续下一个方向。

不能因为 GPU 预算有限而跳过剩余方向的 CPU 审计。

不能因为某个候选正向，就提前停止其他方向的基本筛选。

但对于已经明确缺少数据、算法重复或收益上限不足的方向，可以停止昂贵训练。

不得修改冻结 MatterGPT、C2、D4 历史权重。

不得解封 P146 Final。

不得覆盖 P0–P224 历史成果。

所有新增源码、配置、模型权重、数据和报告生成 SHA256 清单。

**本轮最终目标：不是从 20 个方向中找一个看起来复杂的网络，而是找到一个真正能够改善 MatterGPT 自回归生成、具有独立算法机制、超过公平强基线并能经受硕士论文答辩的第二创新点。**