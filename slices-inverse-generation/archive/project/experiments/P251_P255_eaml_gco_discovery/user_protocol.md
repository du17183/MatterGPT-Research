# P251–P255：MatterGPT 第二创新点定向探索
# EAML + GCO：等价表示边缘似然与双属性梯度冲突优化

## 一、总体研究目标

项目根目录：

@PROJECT_ROOT@/

研究对象：

MatterGPT + SLICES + Transformer + C2。

硕士论文方向：

《基于深度学习的材料逆向生成研究》。

第一创新点已经确定：

**C2：基于动态周期拓扑状态的 SLICES 自回归约束解码算法。**

第二创新点尚未确定。

本轮只研究两个候选算法。

### 方向 A：EAML

Equivalence-Aware Marginal Likelihood。

中文：基于等价表示边缘似然的晶体自回归生成算法。

核心问题：

同一个周期晶体可能对应多个合法的 SLICES 序列。普通 MatterGPT 只学习其中一个序列的似然，可能过度依赖人为选择的序列化形式。

研究直接优化同一个晶体等价类的总生成概率。

### 方向 B：GCO

Gradient Conflict Optimization for Multi-property Autoregressive Generation。

中文：面向双属性条件自回归生成的梯度冲突优化算法。

核心问题：

形成能和带隙是两个不同的属性条件，可能在共享 Transformer 参数上产生优化冲突。

研究是否存在稳定的梯度冲突，以及能否通过适合 MatterGPT 自回归结构的梯度协调机制改善双属性生成。

本轮最终目标：

1. 验证 EAML 是否具有独立的算法收益。
2. 验证 GCO 是否存在真实且稳定的梯度冲突。
3. 对通过前置门的方向进行真实 MatterGPT 训练。
4. 使用冻结 C2 进行自由生成评价。
5. 与普通 MLE、随机等价增强、普通多任务优化等强基线比较。
6. 选出最有希望的第二创新点。
7. 生成 P255 完整研究报告。

不预设任何一个候选必然成功。

---

# 二、历史成果与冻结要求

首先读取 P0–P250 的相关实验源码、报告和权重。

重点读取：

- P115–P119：C2+D4 正式系统。
- P122–P134：周期图和 Transformer 算法探索。
- P146：MatterGPT 学习能力诊断。
- P147–P158：自监督和周期事件编码。
- P160–P173：图算法与计算机科学方向。
- P195–P205：条件生成及组成生成。
- P206–P210：联合属性概率建模。
- P211–P215：属性目标重标注。
- P225–P246：20 项计算机算法探索。
- P247–P250：PFGP 前缀未来周期图预测。

尤其读取：

P246 的 I09、I03 具体实验记录。

不能只读取最终汇总表。

## 2.1 EAML 历史证据

历史随机等价视图增强实验中：

1,734 / 1,847 个视图可用。

这一成果需要重新核实：

- 原始数据。
- 等价关系定义。
- 可用视图比例。
- 随机增强训练结果。
- 训练预算。
- 自由生成结果。
- 原始失败记录。

此前的随机等价视图增强不能直接包装为 EAML。

必须证明新边缘似然目标相对随机增强存在独立增量。

## 2.2 GCO 历史证据

读取 P225–P246 中 I03 的全部记录。

核查：

- 是否计算过形成能和带隙的独立梯度。
- 梯度冲突出现的频率。
- 不同 Transformer 层的冲突。
- 不同 Token 阶段的冲突。
- 是否存在梯度尺度差异。
- 是否完成 PCGrad 或 GradNorm 对照。
- 是否有真实自由生成评价。

不能将已有实验直接重新执行并命名为 GCO。

如果历史 I03 已经完成了某个机制，应将其作为基线。

## 2.3 冻结内容

保持冻结：

- 原始 MatterGPT Checkpoint。
- 原始 SLICES Tokenizer。
- C2 动态约束解码。
- D4 候选选择。
- P96 CIF 重建。
- ALIGNN 属性代理。
- 原始结构等价判断。
- 原始数据划分。
- P0–P250 历史成果。
- P146 封存的 160 个 Final 组成。

不得覆盖历史实验。

不得修改原始 C2。

所有新训练使用独立 Checkpoint。

P146 Final 不读取、不解封、不参与训练或模型选择。

---

# 三、统一实验协议

EAML 和 GCO 尽可能共享：

- 同一 MatterGPT 初始化权重。
- 同一认证训练数据。
- 同一验证集。
- 同一独立目标测试集。
- 同一 Tokenizer。
- 同一 C2。
- 同一训练优化器。
- 同一训练 Token 曝光。
- 同一训练预算。
- 同一 Checkpoint 选择规则。

主要评价：

结构指标：

- SLICES 合法率。
- C2 通过率。
- CIF 合理率。
- 合理唯一 CIF 率。
- 周期图等价类命中率。
- Novelty。
- 结构多样性。

属性指标：

- 形成能 MAE。
- 带隙 MAE。
- 形成能命中率。
- 带隙命中率。
- 联合属性命中率。
- 合格唯一 CIF 率。
- 属性响应斜率。

效率指标：

- Token 吞吐。
- 端到端生成时间。
- 训练 FLOPs。
- GPU·h。
- 每个合格唯一 CIF 的计算成本。

建议实际收益门槛：

相对最强公平基线：

- 合理唯一 CIF 率提高至少 3pp；或
- 双属性合格唯一 CIF 率提高至少 3pp；或
- 质量非劣时端到端合格唯一 CIF 吞吐提高至少 10%。

具体主要终点必须在 Pilot 开始前冻结。

所有失败计入请求分母。

以独立组成或独立属性目标作为主要统计单位。

---

# 四、P251：EAML 等价表示边缘似然

本阶段优先开展。

## 4.1 认证等价 SLICES 数据集

读取历史等价视图数据。

建立：

structure_id。

equivalence_class_id。

sequence_id。

SLICES_tokens。

canonical_sequence。

view_generation_method。

view_sampling_probability。

equivalence_validation_result。

SHA256。

必须确认同一等价类中的不同序列确实对应同一个周期晶体。

等价判断必须保留：

- 元素身份。
- 计量关系。
- 周期边。
- 多重边。
- 自镜像边。
- 周期平移标签。
- 已认证 Gauge 变换。
- 原始几何身份或对应的认证结构身份。

不能仅因为两个有限图同构就认定它们是同一个晶体。

不能把具有不同真实几何的结构错误合并。

不能把相同组成的不同晶体当作等价表示。

不能将随机 Token 重排当作合法等价变换。

优先使用历史已经认证的 SLICES 等价变换。

## 4.2 等价类大小分析

统计：

- 每个结构的合法等价序列数。
- 可枚举等价序列数。
- 不同结构之间的等价类大小差异。
- 序列长度分布。
- 等价变换类型。
- 等价关系传递性。
- 重复序列比例。
- 等价类是否能够完整枚举。

必须明确区分：

完整等价类。

有限认证视图集合。

随机采样视图集合。

如果只能获得部分视图，不得将其称为完整等价类。

## 4.3 普通 MLE

原始 MatterGPT：

\[
L_{\mathrm{MLE}}
=
-\log p_\theta(x_1\mid y)
\]

其中每个结构只选择一个规范序列。

作为基础对照。

## 4.4 随机等价视图增强

对于同一个结构随机采样一个合法表示：

\[
x\sim q(x\mid G)
\]

训练：

\[
L_{\mathrm{Aug}}
=
-\mathbb E_{x\sim q}
\log p_\theta(x\mid y)
\]

该方法作为历史强基线。

保持每个结构的总训练曝光与普通 MLE 一致。

## 4.5 多视图平均似然

对同一个结构采样 K 个合法表示：

\[
L_{\mathrm{Multi}}
=
-\frac{1}{K}
\sum_{k=1}^{K}
\log p_\theta(x_k\mid y)
\]

作为多视图训练基线。

必须区分：

多视图平均负对数似然。

等价类总概率最大化。

两者不是同一个目标。

## 4.6 EAML 精确边缘似然

对于可完整枚举的有限等价表示集合：

\[
\mathcal E_K(G)
=
\{x_1,\ldots,x_K\}
\]

研究：

\[
\boxed{
L_{\mathrm{EAML}}
=
-\log
\sum_{x\in\mathcal E_K(G)}
p_\theta(x\mid y)
}
\]

所有序列概率必须使用完整自回归概率。

包括：

- BOS 约定。
- 所有有效 Token。
- EOS 概率。
- 原始模型的概率定义。

不能直接使用长度归一化概率代替完整序列概率。

如果序列长度不同，必须报告长度影响，并设置相应控制实验。

EAML 的目标是提升一个认证晶体等价类的总概率质量，而不是要求模型平均地提高所有序列的概率。

## 4.7 不完全枚举时的采样估计

如果无法枚举全部等价表示，使用具有已知采样概率的 proposal：

\[
q(x\mid G)
\]

重要性权重：

\[
w(x)=
\frac{p_\theta(x\mid y)}
{q(x\mid G)}
\]

研究：

\[
\log
\left(
\frac{1}{K}
\sum_{k=1}^{K}w(x_k)
\right)
\]

但必须注意：

对数重要性估计存在有限样本偏差。

如果只采样到部分等价视图，估计的对象只是该采样支持集上的概率质量，不得宣称已经得到完整等价类概率。

必须报告：

- proposal 分布。
- 采样概率。
- 有效样本量。
- 权重方差。
- 等价视图覆盖率。
- 不同 K 的估计稳定性。

如果无法获得有效采样概率，不能假装使用了无偏重要性估计。

可以退回到有限认证视图集合上的 EAML，并明确研究边界。

## 4.8 EAML 关键对照

至少比较：

E0：Canonical MLE。

E1：Random Equivalent Augmentation。

E2：Multi-view Average NLL。

E3：Exact EAML。

E4：Importance-weighted EAML。

E5：随机打乱等价类分组负控。

E6：相同结构重复曝光但不使用等价表示的控制。

必须控制：

- 独立结构数量。
- Token 总曝光。
- 参数量。
- 训练 FLOPs。
- Batch Token 数。
- 优化器更新次数。
- 等价视图采样成本。

不能让 EAML 因为读取更多序列而免费获得更多训练数据。

## 4.9 EAML 自由生成评价

使用冻结 MatterGPT+C2。

评价：

- 合理 CIF 率。
- 合理唯一 CIF 率。
- 结构等价类命中率。
- Novelty。
- 不同等价表示之间的结构归并率。
- 训练集等价类复现率。
- 双属性代理命中率。

重点判断：

EAML 是否让模型更容易生成训练结构的其他合法表示？

还是能够生成未见过的周期晶体结构？

这两个结果必须分开报告。

## 4.10 P251 输出

- P251_Equivalence_Data_Audit.md
- P251_Equivalence_Class_Manifest.csv
- P251_Exact_View_Coverage.csv
- P251_Probability_Estimator.md
- P251_EAML_Mathematical_Definition.md
- P251_Likelihood_Comparison.csv
- P251_Compute_Cost.md
- P251_GO_STOP_Decision.md

---

# 五、P252：EAML 真实训练与生成收益

只有 P251 数据及数学定义通过才开展。

## 5.1 训练模型

使用相同 MatterGPT 初始化。

建立：

E0：Canonical MLE。

E1：Random Equivalent Augmentation。

E2：Multi-view Average NLL。

E3：EAML。

E4：重要性加权 EAML。

E5：随机等价类负控。

优先使用相同的训练参数量和更新预算。

如果不同方法 Token 曝光无法完全一致，必须进行等 Token 与等 FLOPs 双重比较。

## 5.2 训练充分性

保存：

- 训练曲线。
- AR Loss。
- EAML Loss。
- 验证似然。
- 结构等价类覆盖率。
- Token 曝光。
- 参数量。
- FLOPs。
- Checkpoint。

先进行 32、128 条结构的小样本过拟合测试。

确认：

同一结构的多个表示能够被正确识别。

等价序列不会跨越数据划分。

EAML 概率求和实现没有重复计算同一个序列。

## 5.3 生成实验

在新组成和新属性目标上生成。

比较：

- 原始 MatterGPT+C2。
- 随机等价增强+C2。
- 多视图平均似然+C2。
- EAML+C2。

D4 作为单独系统对照。

不能将 D4 收益归因于 EAML。

## 5.4 EAML 放行门槛

必须满足：

1. EAML 与普通增强的目标函数存在明确差异。
2. 实际结构等价类概率有提升。
3. 相比随机等价视图增强有独立收益。
4. 真实合理唯一 CIF 生成具有改善空间。
5. 没有严重 Novelty 下降。
6. 等预算强对照通过。

如果只改善序列 NLL，没有改善结构级生成结果：

标记 STOP 或 INCONCLUSIVE。

输出：

- P252_EAML_Training_Results.csv
- P252_Learning_Curves.csv
- P252_Likelihood_Analysis.md
- P252_Equivalent_Class_Generation.csv
- P252_Generation_Results.csv
- P252_Paired_Effects.csv
- P252_GO_STOP_Decision.md

---

# 六、P253：GCO 双属性梯度冲突诊断

本阶段以 CPU 和少量 GPU 梯度分析为主。

不预设形成能与带隙一定存在梯度冲突。

## 6.1 数据审计

读取 2,379 条结构—双属性监督对的真实数据。

核查：

- DFT 标签来源。
- 计算协议。
- 形成能单位。
- 带隙单位。
- 归一化方式。
- 结构身份。
- 组成分布。
- 属性分布。
- 训练与验证身份。

只有同协议、可认证的属性对进入正式梯度实验。

如果标签来源不一致，先分组。

## 6.2 必须明确梯度任务定义

不能简单将同一个 AR Loss 复制两份，然后宣称形成能和带隙存在梯度冲突。

必须构建有明确语义的两个训练任务。

任务 E：

使用形成能条件进行条件生成：

\[
L_E=-\log p_\theta(x\mid E,\mathrm{MASK}_B)
\]

任务 B：

使用带隙条件进行条件生成：

\[
L_B=-\log p_\theta(x\mid \mathrm{MASK}_E,B)
\]

其中 MASK 表示明确训练过的属性条件缺失输入。

如果 MatterGPT 原始模型不支持属性缺失条件，必须增加统一的 Condition Dropout 训练协议，并在所有对照中保持一致。

同时建立辅助属性预测任务作为独立诊断：

\[
L_E^{aux},L_B^{aux}
\]

但不能将辅助预测头的梯度冲突直接解释为 AR 生成 Loss 的冲突。

分别报告：

- 属性预测任务梯度。
- 单属性条件生成任务梯度。
- 双属性联合生成任务梯度。

## 6.3 梯度冲突测量

计算：

\[
\cos(g_E,g_B)
=
\frac{g_E^\top g_B}
{\|g_E\|\|g_B\|}
\]

分别统计：

- 全模型。
- Embedding 层。
- Transformer 各层。
- Attention 参数。
- FFN 参数。
- 条件融合模块。
- 不同 Token 语义阶段。

至少使用多个独立 Mini-batch 和多个随机 Seed。

使用 Bootstrap 计算置信区间。

同时控制梯度尺度差异。

不能只报告平均余弦相似度。

需要报告：

- 冲突比例。
- 正向比例。
- 零附近比例。
- 梯度范数。
- 不同层冲突。
- 不同目标区域冲突。
- 不同组成冲突。

## 6.4 诊断负控

至少包含：

1. 随机置乱形成能标签。
2. 随机置乱带隙标签。
3. 固定平均属性。
4. 相同属性重复任务。
5. 不同随机 Mini-batch。
6. 普通联合 MLE。

判断观测到的冲突是否超过随机噪声。

## 6.5 GCO 放行门槛

只有当以下情况同时存在才进入训练：

- 形成能和带隙任务具有真实独立监督。
- 共享 Transformer 参数存在稳定梯度冲突。
- 冲突不是简单梯度尺度差异。
- 冲突在多个 Mini-batch 和训练阶段复现。
- 任务冲突与最终属性控制存在可解释联系。

如果梯度大部分一致，停止 GCO。

如果只有辅助预测头发生冲突，但生成任务不存在稳定冲突，不能宣称 GCO 解决了 MatterGPT 生成问题。

## 6.6 P253 输出

- P253_Label_Audit.md
- P253_Task_Definition.md
- P253_Gradient_Cosine.csv
- P253_Layerwise_Conflict.csv
- P253_Token_Phase_Conflict.csv
- P253_Gradient_Norms.csv
- P253_Negative_Control.csv
- P253_GO_STOP_Decision.md

---

# 七、P254：GCO 算法 Pilot 与真实生成对照

只有 P253 通过才开展。

## 7.1 算法对照

建立：

G0：普通双属性联合 MLE。

G1：固定权重多任务训练。

G2：GradNorm。

G3：PCGrad。

G4：基于实际冲突诊断设计的自适应梯度协调方法。

G5：随机梯度投影负控。

G4 必须在 P253 的真实冲突模式基础上设计。

例如：

- 不同 Transformer 层使用不同协调策略。
- 只在稳定冲突层执行梯度投影。
- 按 Token 语义阶段调节任务权重。
- 根据冲突程度动态调整梯度协调强度。

不能把普通 PCGrad 改名为 GCO。

如果没有足够的独立算法设计，保留 PCGrad 为基线，不宣称原创。

## 7.2 训练预算

所有方法：

- 相同 MatterGPT 初始化。
- 相同训练结构。
- 相同 Token 曝光。
- 相同优化器。
- 相同训练更新预算。
- 相同超参数搜索预算。
- 相同 Checkpoint 选择规则。

梯度投影额外成本必须计入。

如果 GCO 需要额外反向传播，不能忽略。

## 7.3 自由生成评价

全部训练模型使用原始 C2。

主要评价：

- 合理 CIF 率。
- 合理唯一 CIF 率。
- 形成能命中率。
- 带隙命中率。
- 联合属性命中率。
- 合格唯一 CIF 率。

辅助评价：

- 训练 Loss。
- 属性预测误差。
- 梯度冲突比例。
- Token 吞吐。
- 训练时间。

重点判断：

梯度冲突减少是否真正转化为双属性生成收益。

如果梯度冲突指标改善但自由生成没有收益，不放行第二创新点。

## 7.4 P254 输出

- P254_GCO_Algorithm.md
- P254_Training_Results.csv
- P254_Gradient_Intervention.csv
- P254_Training_Curves.csv
- P254_Property_Response.csv
- P254_Generation_Results.csv
- P254_Paired_Effects.csv
- P254_Compute_Cost.md
- P254_GO_STOP_Decision.md

---

# 八、P255：EAML 与 GCO 综合比较及独立确认

本阶段是最终报告阶段。

如果 EAML 和 GCO 都没有通过 Pilot：

P255 不启动昂贵独立训练。

直接完成完整负结果报告。

如果一个方向通过：

优先对该方向进行独立确认。

如果两个方向都通过：

比较二者的实际生成收益、原创性、训练成本和论文适配性。

## 8.1 独立确认

使用未参与训练和模型选择的新组成及属性目标。

建议至少三个独立训练 Seed。

不能用推理随机 Seed 替代训练 Seed。

根据 P252/P254 的目标级方差进行功效分析。

样本不足时标记 INCONCLUSIVE。

## 8.2 主要指标

建议统一主要终点：

**RAW 合理唯一 CIF 率。**

如果某方向主要针对属性控制，可以提前锁定双属性合格唯一 CIF 率为主要终点。

实际意义门槛：

相对最强公平基线提高至少 3pp。

同时配对置信区间支持正向收益。

质量护栏：

- 合理 CIF 率下降不超过 2pp。
- 合理唯一 CIF 率下降不超过 2pp。
- 双属性联合命中率下降不超过 2pp。
- 同组成结构距离相对下降不超过 5%。
- Novelty 不出现明显退化。

所有失败计入请求分母。

## 8.3 原创性审查

EAML 必须核查：

- Marginal Likelihood。
- Latent Structure Marginalization。
- Data Augmentation。
- Multi-view Learning。
- Group-invariant Learning。
- Equivalence Class Learning。
- Sequence-level Probability Modeling。

GCO 必须核查：

- Multi-task Learning。
- PCGrad。
- GradNorm。
- Nash-MTL。
- Gradient Surgery。
- Multi-objective Optimization。
- Conditional Autoregressive Generation。

必须明确：

普通等价视图增强不是原创。

普通边缘似然不是原创。

普通 PCGrad 不是原创。

普通梯度加权不是原创。

只有针对 MatterGPT、SLICES 等价结构和双属性条件生成提出了可验证的新增机制，并具有独立生成收益，才允许列为第二创新点。

## 8.4 最终排序

按照以下维度评价：

| 维度 | 权重 |
|---|---:|
| 独立算法机制 | 20% |
| 实际生成收益 | 25% |
| 统计可信度 | 20% |
| 原创性 | 15% |
| 数据可行性 | 10% |
| 计算成本 | 5% |
| 论文适配性 | 5% |

评分不能代替 GO/STOP 门槛。

如果两个方法都失败，必须如实说明。

不得为了给出第二创新点而强行选择。

---

# 九、资源预算

本轮 GPU 总预算上限：

**12 GPU·h。**

建议：

| 阶段 | GPU 上限 |
|---|---:|
| P251 等价数据审计 | 0 |
| P252 EAML 训练与生成 | 4 |
| P253 梯度冲突诊断 | 0.5 |
| P254 GCO Pilot | 4 |
| P255 最强方向独立确认 | 3.5 |
| 合计 | 12 |

预算为上限，不要求耗尽。

优先使用实际空闲 GPU。

不抢占其他项目。

执行前检查：

- GPU 使用率。
- 显存。
- 现有进程。
- 其他共享任务。

不得杀死已有共享进程。

如果没有合适空闲 GPU，先完成 CPU 审计，不要擅自抢占。

训练不足时标记 BUDGET_LIMITED。

不能把未充分训练的结果当成算法失败。

CPU 单独记录：

- 等价类枚举。
- 结构认证。
- Token 处理。
- 梯度统计。
- CIF 重建。
- 结构去重。
- 属性评价。

---

# 十、实验目录与最终交付

建立：

@PROJECT_ROOT@/experiments/P251_P255_eaml_gco_discovery/

如果目录已经存在，选择新的唯一实验目录，不覆盖历史成果。

子目录：

P251_equivalence_data_audit/

P252_eaml_training/

P253_gradient_conflict_diagnosis/

P254_gco_training/

P255_final_decision/

最终必须交付：

1. P255_README.md
2. P255_EAML_Data_Audit.md
3. P255_Equivalence_Class_Manifest.csv
4. P255_EAML_Mathematical_Definition.md
5. P255_EAML_Training_Results.csv
6. P255_EAML_Generation_Results.csv
7. P255_EAML_Likelihood_Comparison.csv
8. P255_GCO_Gradient_Analysis.md
9. P255_GCO_Algorithm_Definition.md
10. P255_GCO_Training_Results.csv
11. P255_GCO_Generation_Results.csv
12. P255_Independent_Confirmation.csv
13. P255_Paired_Effects.csv
14. P255_Compute_Cost_Summary.md
15. P255_Literature_Novelty_Audit.md
16. P255_20_Year_Research_Comparison.md
17. P255_Claim_Evidence_Matrix.md
18. P255_Second_Contribution_Ranking.md
19. P255_GO_STOP_Decision.md
20. P255_Thesis_Recommendation.md
21. SHA256SUMS

保留：

- 所有源码。
- 所有训练权重。
- 所有配置。
- 所有数据 Manifest。
- 等价类认证记录。
- 梯度统计。
- 自由生成结果。
- CIF。
- 属性代理结果。
- 失败记录。
- 训练曲线。
- 计算成本。

未执行实验标记 NOT_RUN。

不得伪造训练或生成结果。

---

# 十一、最终 GO/STOP 标准

EAML：

PILOT_GO：

等价类边缘似然超过随机等价增强及普通 MLE，且真实结构级生成有正向收益。

CONDITIONAL_GO：

序列级概率质量有改善，但生成收益或独立 Seed 尚未确认。

STOP：

仅训练 Loss 改善，未改善真实结构生成。

DATA_BLOCKED：

无法获得足够认证的等价表示。

IMPLEMENTATION_BLOCKED：

等价关系或概率估计实现错误。

GCO：

PILOT_GO：

存在稳定的双属性梯度冲突，新增协调机制超过 PCGrad、GradNorm 和固定权重强基线，并改善真实生成。

CONDITIONAL_GO：

梯度冲突成立，但生成收益尚未完成独立确认。

STOP：

冲突不稳定，或者减少梯度冲突没有带来生成收益。

DATA_BLOCKED：

缺少同协议双属性监督。

IMPLEMENTATION_BLOCKED：

任务定义或梯度计算错误。

最终：

只有具有独立算法机制、实际生成收益和充分证据的方向，才能进入第二创新点。

---

# 十二、立即执行

1. 启动 P251，读取历史 I09 等价表示数据和 I03 梯度实验。
2. 优先认证等价 SLICES 结构身份。
3. 建立 EAML 精确边缘似然与采样估计实现。
4. 与随机等价增强、普通多视图平均 NLL 进行等预算比较。
5. 并行完成 GCO 双属性梯度冲突诊断。
6. 如果梯度冲突稳定，开展 GCO 真实训练。
7. 两个方向分别使用冻结 C2 完成自由生成评价。
8. 对有正向结果的方向开展独立确认。
9. 生成 P255 完整研究报告。
10. 明确推荐哪个方向最适合成为 MatterGPT 第二创新点。

不需要逐阶段等待人工确认。

某个方向失败时继续另一个方向。

如果 EAML 通过而 GCO 失败，优先推进 EAML。

如果 GCO 通过而 EAML 失败，优先推进 GCO。

如果两者都通过，比较独立收益，不要为了组合而强行叠加。

如果两者都失败，明确报告第二创新点仍未找到，不要编造创新。

**本轮最终目标：在 MatterGPT 的概率建模和多任务优化两个不同层面，找到真正能够改善 SLICES 晶体结构自回归生成的算法，并通过真实生成、强基线和独立确认，最终给出一份完整、可追溯的 P255 研究报告。**