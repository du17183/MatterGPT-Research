# P256–P260：MatterGPT 第二创新点定向探索
# APCL：属性保持的自适应约束似然训练
# I18：Best-of-K 教师蒸馏

## 一、总体研究目标

项目根目录：

@PROJECT_ROOT@/

研究对象：

MatterGPT + SLICES + Autoregressive Transformer + C2。

硕士论文：

《基于深度学习的材料逆向生成研究》。

第一创新点：

**C2：基于动态周期拓扑状态的自回归约束解码算法。**

第二创新点尚未确定。

本轮重点研究两个候选算法。

### 方向 A：APCL

Adaptive Property-preserving Constrained Likelihood。

中文：属性保持的自适应约束似然训练算法。

研究问题：

P246 的 I13 约束归一化似然提高了合理唯一 CIF 产出，但形成能代理命中率下降 10.42 个百分点。

研究如何在提高 C2 合法 Token 概率的同时，保留 MatterGPT 原有的属性条件分布。

核心候选机制：

1. 全词表 MLE 与 C2 合法集合归一化联合训练。
2. 基于 C2 状态的自适应约束损失权重。
3. 冻结参考 MatterGPT 的概率分布保持。
4. 约束状态复杂度与属性条件响应的联合分析。

### 方向 B：I18 Best-of-K Teacher Distillation

中文：多候选教师指导的自回归晶体生成蒸馏算法。

研究问题：

MatterGPT 通过多个候选和 D4 选择，可以获得质量较好的晶体，但单路径生成不一定能够直接获得这些搜索收益。

研究如何把多候选搜索得到的结构知识蒸馏回单路径 MatterGPT。

核心候选机制：

1. 冻结 MatterGPT 生成候选集合。
2. 利用 C2、CIF 和属性评价建立教师候选。
3. 通过质量与多样性约束形成教师分布。
4. 使用候选权重进行 Transformer 序列级监督训练。
5. 让学生模型在单路径生成时获得更好的质量。

本轮最终目标：

- 分析 I13 的属性质量退化原因。
- 实现 APCL 并开展真实训练。
- 检验 APCL 是否能同时改善结构和属性指标。
- 如果 APCL 未通过，开展 I18 教师蒸馏。
- 比较 APCL、I18 和普通 MLE。
- 最终判断是否找到 MatterGPT 的第二创新点。

不预设任何方向一定成功。

---

# 二、历史实验及冻结要求

完整读取 P0–P255 相关实验源码和报告。

重点：

- P246 I13 约束归一化似然。
- P246 I16 周期图不变量辅助学习。
- P251–P255 EAML。
- P251–P255 GCO。
- P115–P119 C2+D4。
- P146 MatterGPT 学习能力诊断。
- P200–P210 自由组成和属性反馈实验。
- P211–P215 目标窗口重标注。
- P225–P246 20 项算法探索。

## 2.1 P246 I13 已知结果

| 方法 | 合理唯一 CIF 率 |
|---|---:|
| 普通 MLE | 基线 |
| I13 约束归一化似然 | +3.125pp |
| 配对 95% CI | [0.00,+6.25]pp |

但形成能代理命中率下降：

**10.42 个百分点。**

实验限制：

- 12 个开发目标。
- 一个训练 Seed。
- 独立面板未使用。
- GPU 实耗为 0。

因此 I13 只提供了探索性机制线索。

不能直接称为已经确认的算法收益。

## 2.2 P255 EAML/GCO 结论

EAML：

- 有限轨道对数概率质量改善 0.364 nat。
- 合理唯一 CIF 产出没有稳定改善。

GCO：

- 真实生成梯度 0/144 次冲突。
- 平均梯度余弦 0.975。
- 不再继续开展普通梯度协调。

本轮不重新开启 EAML 和 GCO。

## 2.3 冻结成果

保持：

- 原始 MatterGPT Checkpoint。
- C2 动态周期拓扑约束。
- D4 候选选择。
- 原始 SLICES Tokenizer。
- P96 CIF 重建。
- ALIGNN 属性代理。
- 原始结构等价判断。
- P0–P255 历史成果。
- P146 封存的 160 个 Final 组成。

不修改原始模型和历史权重。

所有新训练使用独立 Checkpoint。

不得覆盖 P0–P255。

P146 Final 不读取、不解封。

C2 的原始规则保持冻结。

D4 作为独立系统模块和候选选择基线，不把 D4 的收益归因于 APCL 或 I18。

---

# 三、统一实验协议

所有训练臂尽可能使用：

- 相同 MatterGPT 初始化。
- 相同认证训练数据。
- 相同训练/验证/测试划分。
- 相同优化器。
- 相同训练 Token 曝光。
- 相同参数更新范围。
- 相同训练 FLOPs。
- 相同 Checkpoint 选择规则。
- 相同推理 C2。
- 相同属性评价器。

数据划分必须按照结构等价类和组成分组，避免同一晶体的不同 SLICES 表示跨训练和测试集合。

独立确认目标不能参与：

- 训练。
- 超参数选择。
- Checkpoint 选择。
- D4 参数调整。
- 蒸馏教师选择。

统一主要指标：

结构质量：

- SLICES 合法率。
- C2 通过率。
- 合理 CIF 率。
- 合理唯一 CIF 率。
- Novelty。
- 结构多样性。

属性控制：

- 形成能 MAE。
- 带隙 MAE。
- 形成能代理命中率。
- 带隙代理命中率。
- 联合属性命中率。
- 合格唯一 CIF 率。
- 形成能响应斜率。
- 带隙响应斜率。

效率：

- Token 吞吐。
- 推理前向次数。
- P96 重建成本。
- ALIGNN 评价成本。
- GPU·h。
- 端到端合格唯一 CIF/min。

建议实际收益门槛：

- RAW 合理唯一 CIF 率提高至少 3pp；或
- 双属性合格唯一 CIF 率提高至少 3pp；或
- 属性 MAE 相对降低至少 10%；或
- 在质量非劣情况下端到端合格唯一 CIF 吞吐提高至少 10%。

同时必须通过属性和结构质量护栏。

所有失败计入请求分母。

以独立组成或独立属性目标作为主要统计单位。

---

# 四、P256：I13 失败归因与 APCL 机制诊断

本阶段必须先完成。

主要使用 CPU 和冻结 MatterGPT 前向，不立即启动大规模训练。

## 4.1 复现 I13

读取 I13 原始实现。

明确：

- 普通 MLE 的损失定义。
- 合法集合归一化损失。
- C2 合法 Token 集合。
- 训练 Token 数量。
- 训练更新次数。
- 训练 Seed。
- 形成能和带隙条件输入。
- 12 个开发目标的逐目标结果。
- 形成能命中率下降来源。

在能够取得原始代码和权重的情况下，复算关键指标。

不能仅凭最终报告推断属性退化原因。

## 4.2 Token 级归因

对相同验证前缀，分别计算：

原始 MatterGPT 全词表分布：

p_ref(v|s,y)。

约束归一化分布：

p_ref^C(v|s,y)。

其中：

A(s) 是当前 C2 状态允许的 Token 集合。

\[
p_\theta^C(v\mid s,y)
=
\frac{\exp z_v}
{\sum_{u\in A(s)}\exp z_u},
\quad v\in A(s)
\]

统计：

- 真实下一个 Token 概率。
- 真实 Token 的合法集合概率。
- 非法 Token 概率质量。
- 合法 Token 内的概率重分配。
- 分支状态变化。
- 不同 Token 类型的概率变化。

特别检查：

节点声明。

周期边。

端点引用。

闭合事件。

EOS。

分析形成能和带隙目标变化后，各阶段 Token 分布是否发生不同程度的变化。

## 4.3 属性退化归因

将验证数据分组：

- 形成能目标区间。
- 带隙目标区间。
- 不同组成。
- 不同元素组合。
- 不同 SLICES 语义阶段。
- 不同 C2 状态。
- 不同合法 Token 集合大小。

检查：

1. 哪些 Token 位置造成形成能控制下降？
2. 带隙控制是否同样受到影响？
3. 是否存在合法集合归一化导致的条件分布塌缩？
4. 是否只是训练预算不足？
5. 是否存在目标分布不平衡？
6. 是否因为 C2 过滤概率质量过大？
7. 是否因为某些训练目标的合法集合过小？

## 4.4 参考分布保持诊断

使用冻结 MatterGPT 作为参考模型。

对于同一个：

- 训练前缀。
- 属性条件。
- C2 状态。

计算参考模型和新训练模型的概率分布差异。

候选指标：

- Full-vocabulary KL。
- Legal-set KL。
- Jensen-Shannon Divergence。
- 目标条件变化前后的分布差异。

重点检查：

约束训练是否使模型丢失了原始模型在形成能和带隙条件下的区分能力。

## 4.5 P256 输出

- P256_I13_Reproduction.md
- P256_Token_Level_Attribution.csv
- P256_Constraint_Mass_Analysis.csv
- P256_Property_Degradation_Analysis.md
- P256_Reference_Distribution_Analysis.csv
- P256_GO_STOP_Decision.md

---

# 五、P257：APCL 算法定义与正确性实现

本阶段正式实现候选算法。

## 5.1 基础概率定义

完整词表模型：

\[
p_\theta(v\mid s,y)
=
\operatorname{softmax}(z_\theta)_{v}
\]

C2 合法集合：

\[
A(s)
\]

约束归一化分布：

\[
p_\theta^C(v\mid s,y)
=
\frac{\exp(z_v)}
{\sum_{u\in A(s)}\exp(z_u)}
\]

训练目标 Token 必须属于 A(s)。

如果训练目标 Token 不在合法集合：

停止该样本训练并审计 C2 状态或数据协议。

不能静默跳过。

## 5.2 三个核心损失

普通 MLE：

\[
L_{\mathrm{MLE}}
=
-\log p_\theta(x_t\mid s_t,y)
\]

约束归一化似然：

\[
L_C
=
-\log p_\theta^C(x_t\mid s_t,y)
\]

参考分布保持：

\[
L_{\mathrm{KL}}
=
D_{\mathrm{KL}}
\left(
p_{\mathrm{ref}}(\cdot\mid s_t,y)
\Vert
p_\theta(\cdot\mid s_t,y)
\right)
\]

其中 p_ref 为冻结原始 MatterGPT。

KL 的方向、温度、是否对全部 Token 计算以及是否只在合法集合计算，必须作为明确的算法选择记录。

不允许在没有说明的情况下切换 KL 方向。

## 5.3 固定比例混合

首先研究：

\[
L_{\mathrm{mix}}
=
(1-\lambda)L_{\mathrm{MLE}}
+
\lambda L_C
\]

其中：

\[
0\leq\lambda\leq1
\]

比较多个预注册的 λ。

这一步判断固定混合能否修复 I13 的属性退化。

## 5.4 参考分布保持

进一步：

\[
L_{\mathrm{APCL}}
=
(1-\lambda)L_{\mathrm{MLE}}
+
\lambda L_C
+
\beta L_{\mathrm{KL}}
\]

比较：

A：无 KL。

B：Full-vocabulary KL。

C：Legal-set KL。

其中 Legal-set KL 必须分别将参考模型和学生模型在同一合法集合 A(s) 上归一化。

不能混淆全词表概率和合法集合条件概率。

Full-vocabulary KL 用于保持原始完整条件分布。

Legal-set KL 用于保持合法候选内部的相对概率分配。

二者的效果可能不同，必须实测。

## 5.5 状态自适应权重

研究：

\[
\lambda_t=f(s_t)
\]

候选状态特征：

- 合法 Token 数量。
- 合法集合占全词表的比例。
- 参考模型非法 Token 概率质量。
- C2 语义阶段。
- 当前闭合预算。
- 当前端点引用状态。

定义参考模型的非法概率质量：

\[
m_{\mathrm{invalid}}(s_t,y)
=
1-
\sum_{v\in A(s_t)}
p_{\mathrm{ref}}(v\mid s_t,y)
\]

可以研究：

\[
\lambda_t
=
\operatorname{clip}
\left(
\lambda_0+
\gamma m_{\mathrm{invalid}}(s_t,y),
\lambda_{\min},
\lambda_{\max}
\right)
\]

这是候选设计，不是预先认定的正确公式。

需要比较：

- 固定 λ。
- 仅根据合法集合大小调整。
- 根据非法概率质量调整。
- 根据状态阶段调整。
- 组合自适应调整。
- 随机权重负控。

所有 λ 和 γ 在 Validation 上选择，不能使用独立确认数据调参。

## 5.6 APCL 必须保留属性响应

参考模型分布保持只是代理机制。

不能仅凭 KL 变小就声称属性控制得到保持。

必须独立评价：

- 形成能响应。
- 带隙响应。
- 双属性联合命中。
- 正确目标与置乱目标差异。
- 属性条件分布变化。

如果 KL 让模型完全复制原始 MatterGPT，导致约束收益消失，也不算成功。

## 5.7 P257 训练臂

至少建立：

A0：普通 MLE。

A1：I13 纯约束归一化似然。

A2：固定比例 MLE + 约束似然。

A3：固定比例 + Full-vocabulary KL。

A4：固定比例 + Legal-set KL。

A5：自适应 λ + Full-vocabulary KL。

A6：自适应 λ，不使用 KL。

A7：随机 λ 负控。

先完成最小正确性测试，再进行真实训练。

## 5.8 正确性检查

使用 32 条和 128 条认证结构过拟合。

检查：

- C2 状态回放。
- 合法集合构建。
- 目标 Token 合法性。
- Logsumexp 计算。
- Full-vocabulary KL。
- Legal-set KL。
- 梯度传播。
- 梯度有限性。
- Padding Mask。
- EOS。
- Batch 内不同 C2 状态。
- 训练和推理一致性。

不得把错误的 C2 状态或不合法目标 Token 当成训练数据。

P257 输出：

- P257_APCL_Mathematical_Definition.md
- P257_Implementation.md
- P257_Loss_Ablation.csv
- P257_C2_State_Correctness.csv
- P257_KL_Correctness.csv
- P257_GO_STOP_Decision.md

---

# 六、P258：APCL 真实训练与生成评价

本阶段必须真实训练 MatterGPT。

不能只做离线概率分析。

## 6.1 训练公平性

所有训练臂使用：

- 相同 MatterGPT 初始化。
- 相同训练数据。
- 相同数据划分。
- 相同训练 Token 曝光。
- 相同优化器。
- 相同参数更新范围。
- 相同训练更新预算。
- 相同 Checkpoint 选择规则。

参考模型始终冻结。

C2 始终冻结。

所有方法的额外 KL 前向和反向成本必须记录。

如果某个方法计算量更大，分别报告：

等 Token 预算。

等 FLOPs 预算。

不能只选择对新方法有利的一种预算。

## 6.2 训练顺序

先训练：

A0：普通 MLE。

A1：I13 原始方法。

A2：固定混合。

A3：混合 + Full KL。

A5：自适应混合 + Full KL。

根据验证结果再决定是否开展 A4、A6、A7 的扩展实验。

如果预算允许，完成全部训练臂。

如果预算不足，必须明确标记 NOT_RUN 或 BUDGET_LIMITED。

不能将未执行的实验报告为 STOP。

## 6.3 训练曲线

记录：

- AR Loss。
- Constraint Loss。
- KL Loss。
- λ 分布。
- β。
- 合法 Token 目标概率。
- 非法概率质量。
- 形成能条件响应。
- 带隙条件响应。
- 验证自由生成质量。
- 更新次数。
- Token 曝光。
- GPU·h。

保存多个 Checkpoint。

不能只选择训练 Loss 最低的 Checkpoint。

必须根据预注册验证指标选择。

## 6.4 真实生成

使用冻结 C2 进行自由生成。

比较：

G0：原始 MatterGPT+C2。

G1：I13+C2。

G2：固定混合 APCL+C2。

G3：Full-KL APCL+C2。

G4：自适应 APCL+C2。

G5：APCL+C2+D4。

D4 单独报告，不能将 D4 的收益归因于 APCL。

## 6.5 属性控制实验

执行：

形成能单轴目标干预。

带隙单轴目标干预。

两个属性同时改变。

正确目标。

置乱目标。

固定平均目标。

无当前目标信息。

重点观察：

APCL 是否恢复 I13 损失的形成能命中率。

是否同时保留带隙控制。

是否改善联合属性命中率。

是否降低结构合法性。

是否出现属性响应过度平滑。

## 6.6 P258 放行标准

至少满足：

1. 相比 I13，形成能质量退化得到有效修复。
2. 相比普通 MLE，结构质量有实际增量或明显的质量—预算改善。
3. 相比固定混合，状态自适应机制具有独立价值。
4. 相比无 KL 版本，参考分布保持具有可测量贡献。
5. 没有严重 Novelty 或结构多样性退化。

如果 APCL 只恢复了属性质量，但完全抵消 I13 的结构收益：

标记 STOP 或 INCONCLUSIVE。

如果 APCL 改善结构质量，却仍然损害属性响应：

不允许直接放行。

P258 输出：

- P258_APCL_Training_Results.csv
- P258_Training_Curves.csv
- P258_Property_Response.csv
- P258_Generation_Results.csv
- P258_Paired_Effects.csv
- P258_Quality_Guardrails.csv
- P258_Compute_Cost.md
- P258_GO_STOP_Decision.md

---

# 七、P259：I18 Best-of-K 教师蒸馏 Pilot

只有 APCL 未达到 PILOT_GO，或 APCL 仍存在明显的属性质量—结构质量冲突时，才启动完整 I18 Pilot。

如果 APCL 已有明确正向收益，I18 先进行 CPU 级算法和数据审计，不自动消耗额外 GPU。

## 7.1 核心思想

冻结 MatterGPT+C2 作为教师生成器。

对开发阶段的训练和开发目标生成多个候选：

\[
X_K=\{x_1,\ldots,x_K\}
\]

使用冻结评价协议：

- SLICES 合法性。
- C2。
- CIF 重建。
- 几何合理性。
- 形成能。
- 带隙。
- 结构唯一性。

构建教师候选集合。

然后使用这些候选训练学生 MatterGPT。

目标：

将多候选搜索得到的结构质量改善迁移到单路径自回归生成。

## 7.2 教师候选策略

比较：

T0：随机候选。

T1：属性最优候选。

T2：合理性优先候选。

T3：质量与多样性联合选择。

T4：D4 选择候选。

D4 仅作为已有强选择模块，不将其包装成 I18 新算法。

如果多个候选都属于同一结构等价类，不得重复计入独立教师结构。

## 7.3 教师数据构建

每个教师样本保存：

- 目标属性。
- 完整 SLICES。
- Token 概率。
- 原始生成 Seed。
- C2 状态。
- CIF。
- 属性评价。
- 结构等价类身份。
- 候选排序。
- 选择权重。

只使用开发和训练目标构建教师数据。

独立确认目标不得用于教师生成或选择。

## 7.4 蒸馏训练臂

至少比较：

D0：原始冻结 MatterGPT。

D1：等曝光普通 MLE 续训。

D2：随机候选 SFT。

D3：最佳候选 SFT。

D4：质量与多样性联合教师 SFT。

D5：教师候选加权 MLE。

D6：随机权重负控。

如果 D4 与历史 D4 模块名称冲突，蒸馏实验使用明确的唯一编号，例如 KD-T4。

训练中保持：

- 相同初始化。
- 相同训练 Token 曝光。
- 相同结构曝光。
- 相同优化器。
- 相同训练预算。
- 相同参数量。
- 相同 Checkpoint 选择规则。

## 7.5 教师蒸馏的真正算法贡献

普通 Best-of-K + SFT 本身不是原创。

必须判断是否存在额外机制：

- 教师分布如何归一化。
- 多候选如何保持结构多样性。
- 质量与属性条件如何联合分配权重。
- 不同目标属性区域如何控制教师曝光。
- 如何避免少量容易生成的结构占据训练数据。
- 如何避免模型只学习训练集近邻结构。

如果只是将 D4 最优候选用于普通 SFT：

保留为工程增强或训练基线，不直接宣称第二算法创新。

## 7.6 教师成本核算

必须计算：

- 教师生成成本。
- C2 检查成本。
- P96 重建成本。
- ALIGNN 评价成本。
- 教师筛选成本。
- 学生训练成本。
- 学生推理成本。

比较：

教师 Best-of-K 直接部署。

蒸馏学生单路径部署。

只有在足够多次部署后，蒸馏学生才可能摊薄教师训练成本。

必须计算成本盈亏平衡点。

不能把教师候选生成视为免费。

## 7.7 I18 真实生成评价

评价：

- 合理 CIF 率。
- 合理唯一 CIF 率。
- 形成能命中率。
- 带隙命中率。
- 联合属性命中率。
- Novelty。
- 组成多样性。
- 结构多样性。
- 单路径生成质量。
- 单路径端到端吞吐。

强对照：

普通 MLE 续训。

普通最佳候选 SFT。

随机候选 SFT。

D4 教师 SFT。

等预算教师加权蒸馏。

## 7.8 P259 输出

- P259_Teacher_Data_Manifest.csv
- P259_Candidate_Selection_Analysis.md
- P259_Distillation_Definition.md
- P259_Training_Results.csv
- P259_Generation_Results.csv
- P259_Diversity_Analysis.csv
- P259_Compute_Amortization.md
- P259_GO_STOP_Decision.md

---

# 八、P260：独立比较与最终第二创新点裁决

本阶段必须形成完整最终报告。

如果 APCL 和 I18 均未通过前置门：

P260 不启动昂贵独立训练，完成负结果与论文建议。

如果某个方向通过 Pilot：

优先开展独立目标确认。

如果两个方向都通过：

比较独立算法收益，不强行组合。

## 8.1 独立测试

使用未参与以下环节的新组成和属性目标：

- 训练。
- 参数选择。
- Checkpoint 选择。
- 候选教师选择。
- 超参数调整。

P146 Final 继续封存。

建议根据 P258/P259 目标级配对方差进行功效分析。

原则上使用三个独立训练 Seed。

不能用三个推理随机 Seed 替代三个训练 Seed。

## 8.2 主要指标

主要终点建议：

RAW 合理唯一 CIF 率。

如果采用双属性合格唯一 CIF 率作为主终点，必须在独立实验前锁定。

建议实际收益门槛：

相对最强公平基线至少提高 3pp，并有支持正向收益的配对置信区间。

同时检查：

- 形成能命中率。
- 带隙命中率。
- 联合命中率。
- 合理 CIF 率。
- Novelty。
- 结构多样性。
- 组成多样性。

## 8.3 质量护栏

建议：

- 合理 CIF 率下降不超过 2pp。
- 合理唯一率下降不超过 2pp。
- 形成能命中率下降不超过 2pp。
- 带隙命中率下降不超过 2pp。
- 同组成结构距离下降不超过 5%。
- Novelty 不出现明显退化。

所有具体门槛在正式实验开始前冻结。

## 8.4 统计要求

以独立目标或组成作为主要配对单位。

报告：

- 配对差异。
- 95% CI。
- 多重比较校正。
- Win/Tie/Loss。
- 每个训练 Seed。
- 每个目标的原始结果。

不能将同一个目标的多个候选当作独立统计单位。

## 8.5 最终方法排名

分别评价：

APCL。

I18。

APCL + I18（只有两者独立通过时才进行组合验证）。

原始 MatterGPT+C2。

MatterGPT+C2+D4。

如果 APCL 与 I18 都没有独立收益：

明确裁决 SECOND_CONTRIBUTION_NOT_FOUND。

不得为了满足论文结构而强行选择一个。

## 8.6 P260 最终裁决

GO：

独立算法机制、真实生成收益、质量护栏及独立确认均通过。

CONDITIONAL_GO：

有正向机制和 Pilot 证据，但缺少充分独立确认。

STOP：

没有超过普通 MLE 或最强公平基线。

DATA_BLOCKED：

缺少可认证训练数据。

IMPLEMENTATION_BLOCKED：

训练目标或实现存在错误。

BUDGET_LIMITED：

预算不足以完成必要训练。

INCONCLUSIVE：

现有证据不足以判断。

---

# 九、原创性查新

必须查阅原始论文和相关源码。

APCL 重点：

- Constrained Maximum Likelihood。
- Grammar-Constrained Training。
- Knowledge Distillation。
- Trust Region Optimization。
- KL-Regularized Fine-tuning。
- Constrained Language Modeling。
- Adaptive Loss Weighting。
- Property-preserving Generation。

I18 重点：

- Best-of-N Distillation。
- Self-Training。
- Reward-weighted Maximum Likelihood。
- Dataset Aggregation。
- Quality-Diversity Distillation。
- Search-based Sequence Distillation。
- Candidate Set Distillation。

必须明确：

普通 MLE 与约束 MLE 混合不是原创。

普通 KL 正则不是原创。

普通状态自适应权重不是原创。

普通 Best-of-K + SFT 不是原创。

普通 D4 候选筛选不是原创。

只有证明针对 MatterGPT、C2 和晶体属性条件生成提出了独立的新机制，并且具有真实生成收益，才能将其作为第二创新点。

---

# 十、GPU 与 CPU 预算

本轮 GPU 总预算上限：

**12 GPU·h。**

建议：

| 阶段 | GPU 上限 |
|---|---:|
| P256 I13 归因 | 0 |
| P257 APCL 实现 | 0.5 |
| P258 APCL 训练和生成 | 5 |
| P259 I18 Pilot | 3 |
| P260 最强方向独立确认 | 3.5 |
| 合计 | 12 |

如果 APCL 明确通过，P259 可以缩减为 CPU 审计，释放预算用于 APCL 独立确认。

如果 APCL STOP，优先将资源用于 I18。

预算不要求耗尽。

不抢占其他项目。

启动前必须检查实际 GPU、显存和已有进程。

不得杀死共享进程。

如果没有合适空闲 GPU，先完成 CPU 审计。

训练不足标记 BUDGET_LIMITED，不能误判 STOP。

P96 CIF 重建、ALIGNN 评价和 CPU worker 成本单独登记。

---

# 十一、实验目录与交付

建立：

@PROJECT_ROOT@/experiments/P256_P260_apcl_teacher_distillation/

如果目录已经存在，使用新的唯一目录，不覆盖历史文件。

子目录：

P256_i13_failure_attribution/

P257_apcl_implementation/

P258_apcl_training_generation/

P259_best_of_k_teacher_distillation/

P260_final_decision/

最终交付：

1. P260_README.md
2. P260_I13_Reproduction.md
3. P260_I13_Property_Degradation_Analysis.md
4. P260_Token_Level_Attribution.csv
5. P260_APCL_Mathematical_Definition.md
6. P260_APCL_Loss_Ablation.csv
7. P260_APCL_Training_Results.csv
8. P260_APCL_Generation_Results.csv
9. P260_APCL_Property_Response.csv
10. P260_Teacher_Data_Manifest.csv
11. P260_Teacher_Selection_Results.csv
12. P260_I18_Training_Results.csv
13. P260_I18_Generation_Results.csv
14. P260_Diversity_Analysis.csv
15. P260_Paired_Effects.csv
16. P260_Independent_Confirmation.csv
17. P260_Compute_Cost_Summary.md
18. P260_Literature_Novelty_Audit.md
19. P260_Claim_Evidence_Matrix.md
20. P260_Second_Contribution_Ranking.md
21. P260_GO_STOP_Decision.md
22. P260_Thesis_Recommendation.md
23. SHA256SUMS

所有源码、模型权重、训练日志、数据 Manifest、生成结构、CIF、属性评价和失败记录必须保留。

未执行实验标记 NOT_RUN。

不能伪造数据或统计结果。

---

# 十二、立即执行

第一步：

读取 P246 I13 源码和逐目标生成结果。

第二步：

完成 P256 Token 级属性退化归因。

第三步：

实现 APCL 固定混合、KL 保持和状态自适应机制。

第四步：

通过小样本正确性测试后立即开展 APCL 真实训练。

第五步：

在 MatterGPT+C2 上完成自由生成评价。

第六步：

如果 APCL 没有达到放行门，启动 I18 教师蒸馏 Pilot。

第七步：

如果 APCL 通过，优先使用预算完成其独立确认。

第八步：

比较 APCL、I18 和普通 MLE 的实际收益、质量护栏与计算成本。

第九步：

完成 P260 最终研究报告。

不需要逐阶段等待人工确认。

某个方向失败时，继续另一方向。

但不得在预算不足时同时启动所有训练臂。

不能只依据 Loss 判断成功。

不能把 D4 的收益归因于新算法。

不能将代理评价结果描述成 DFT 物理验证。

不能将一个训练 Seed 的 Pilot 写成正式独立确认。

**最终目标：解决 MatterGPT+C2 中结构合法性与属性条件控制之间的训练权衡，或者将多候选搜索知识有效迁移到单路径自回归 Transformer，找到真正具有独立算法增量和实际晶体生成收益的第二创新点。**

如果 APCL 与 I18 均失败，必须明确报告第二创新点仍未找到，并给出最合理的论文调整建议，不得强行包装。